import asyncio
from random import randint
from typing import Optional, List
from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, HttpUrl, field_validator
from src.controllers.use_qdrant_for_semantic_text_search import (
    use_qdrant_for_semantic_text_search,
)
from src.controllers.use_milvus_for_semantic_text_search import (
    use_milvus_for_semantic_text_search,
)
from src.controllers.process_recall import process_recall
from src.data.postgres_db_utils import DB_POOL_APP_KEY, setup_pg_db
from asyncpg.pool import Pool
from src.controllers.get_recalls import get_recall_notices
from src.data.qdrant_db_utils import get_qdrant_client
from src.data.milvus_db_utils import close_milvus_connection
from src.util.otel_instrumentation import get_tracer, setup_otel_instrumentation


server_wide_values: dict[str, any] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # NOTE: ALL code before the `yield` further below wil run at startup
    # before any requests are received.
    print("##### Running startup functions #####")

    setup_otel_instrumentation(app)
    db_connection_pool: Pool = await setup_pg_db()
    server_wide_values[DB_POOL_APP_KEY] = db_connection_pool

    # NOTE: ALL code after this `yield` is run on shutdown after
    # handling any requests it was sent.
    yield
    print("##### Executing shutdown functions #####")
    get_qdrant_client().close()
    close_milvus_connection()


app = FastAPI(
    title="is-recalled Backend",
    version="0.1.0",
    description="Backend for is-recalled",
    lifespan=lifespan,
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()

    error_details: dict[str, str] = []
    for error in errors:
        print("error loc", error["loc"])
        key = ".".join(map(error["loc"], str))
        value = error["msg"]
        error_details.append({key: value})

    return JSONResponse(
        {"error": "Validation error", "details": error_details}, status_code=400
    )


API_v1 = "/api/v1"


@app.get(f"{API_v1}/")
async def root():
    return {"message": "Hello World"}


class CreateRecallBody(BaseModel):
    url: HttpUrl

    @field_validator("url")
    def check_url(cls, some_string: HttpUrl):
        assert some_string.scheme == "https", "URL must use HTTPS."
        return some_string


KNOWN_RECALL_PUBLISHERS = {"www.gov.uk": True, "recalls-rappels.canada.ca": True}


@app.post(
    f"{API_v1}/recall",
    status_code=200,
    summary="Process a recall notice",
    description="Process a recall notice from a reputable organization.",
)
async def process_recall_notice(body: CreateRecallBody):
    domain = body.url.host
    is_known_publisher = (
        domain in KNOWN_RECALL_PUBLISHERS and KNOWN_RECALL_PUBLISHERS[domain]
    )
    if not is_known_publisher:
        raise StarletteHTTPException(422, "Unrecognized recall publisher.")

    # TODO: should I run this in the background using FastAPI's Background Tasks feature? If I do, change the response code for the request to 204 Accepted
    # https://fastapi.tiangolo.com/advanced/background-tasks/
    await process_recall(server_wide_values[DB_POOL_APP_KEY], str(body.url))
    return JSONResponse({"message": "Recall notice received."})


MAX_URLS_PER_BATCH = 20


async def process_batched_recall_url(url: HttpUrl):
    domain = url.host
    is_known_publisher = (
        domain in KNOWN_RECALL_PUBLISHERS and KNOWN_RECALL_PUBLISHERS[domain]
    )
    if not is_known_publisher:
        return {
            "error": "Unrecognized recall publisher.",
            "metadata": {"url": str(url)},
        }

    # TODO: should I run this in the background using FastAPI's Background Tasks feature? If I do, change the response code for the request to 204 Accepted
    # https://fastapi.tiangolo.com/advanced/background-tasks/
    await process_recall(server_wide_values[DB_POOL_APP_KEY], str(url))
    return {"message": "Recall notice received.", "metadata": {"url": str(url)}}


class CreateRecallsByBatchBody(BaseModel):
    urls: List[HttpUrl]

    @field_validator("urls")
    def check_urls(cls, urls: List[HttpUrl]):
        url_count = len(urls)

        if url_count == 0:
            raise ValueError("No URLs were sent for processing.")

        if url_count > MAX_URLS_PER_BATCH:
            raise ValueError(
                f"Too many URLs were sent for processing. Max {MAX_URLS_PER_BATCH} URLs allowed. Sent: {str(url_count)}"
            )

        for url in urls:
            if url.scheme != "https":
                raise ValueError(f"URL must use HTTPS. Faulty URL: {str(url)}")

        return urls


@app.post(
    f"{API_v1}/batch/recall",
    status_code=200,
    summary="Process a batch of recall notices",
    description=f"Process a batch of recall notices from a list of URLs (max {MAX_URLS_PER_BATCH} URLs).",
)
async def process_recall_notices_batch(body: CreateRecallsByBatchBody):
    futures = []
    for url in body.urls:
        futures.append(process_batched_recall_url(url))
    results = await asyncio.gather(*futures, return_exceptions=True)

    successful: list[dict] = []
    failed: list[dict] = []
    processed_urls: dict[str, bool] = {}
    for result in results:
        if isinstance(result, Exception):
            print(f"Error: {str(result)}")
        elif isinstance(result, dict) and "error" not in result:
            successful.append(result)
            processed_urls[result["metadata"]["url"]] = True
        else:
            failed.append(result)
            processed_urls[result["metadata"]["url"]] = True

    for url in body.urls:
        full_url = str(url)
        if full_url not in processed_urls:
            failed.append({"error": "Unknown error.", "metadata": {"url": full_url}})

    return JSONResponse(
        {
            "successful": successful,
            "failed": failed,
        }
    )


@app.get(
    f"{API_v1}/recalls",
    summary="Get recall notices",
    description="Get a list of recall notices with filtering, sorting, and pagination.",
)
async def get_recalls(
    categories: Optional[str] = None,
    publisher: Optional[str] = None,
    sort_by: str = "recall_date",
    sort_direction: str = "desc",
    limit: int = 10,
    offset: int = 0,
):
    """
    Get recall notices with optional filtering, sorting, and pagination.

    Query Parameters:
    - categories: Filter by product categories (optional)
    - publisher: Filter by recall publisher (optional)
    - sort_by: Field to sort by - recall_date, created_at, or product_name (default: recall_date)
    - sort_direction: Sort order - asc or desc (default: desc)
    - limit: Number of records to return (default: 10, max: 100)
    - offset: Number of records to skip (default: 0)
    """
    # Validate limit
    if limit > 100:
        limit = 100
    elif limit < 1:
        limit = 10

    # Validate offset
    if offset < 0:
        offset = 0

    product_categories = categories.split(",") if categories else None

    recall_notices = await get_recall_notices(
        server_wide_values[DB_POOL_APP_KEY],
        product_categories=product_categories,
        recall_publisher=publisher,
        sort_by=sort_by,
        sort_direction=sort_direction,
        limit=limit,
        offset=offset,
    )

    return {
        "recalls": recall_notices,
        "count": len(recall_notices),
        "limit": limit,
        "offset": offset,
    }


# TODO: add this endpoint
# @app.get(
#     f'{API_v1}/recall/{"{recall_id}"}',
#     summary="Get a recall notice by ID",
#     description="Get a recall notice by its unique identifier.",
# )
# async def get_recall_by_id(recall_id: str):
#     recall_notice = await get_recall_notice_by_id(server_wide_values[DB_POOL_APP_KEY], recall_id)
#     return recall_notice


# TODO: review these ideas.
# - When saving recall notices, create vector representations of the Markdown for the original recall notice AND the product name we extracted from it, and store BOTH of those representations in sepatate columns Postgres. The aim is being if the notice's vector is less similar to the short product_name, the product name's vector might be more similar. This will require some shared key between the two vectors though, e.g. the link of the recall notice or some ID we generate.
# - For "smart" search, issue a query where:
# -- if description is specified, semantically search the vectorized recall column.
# -- if product_name is specified, semantically search the vectorized title column.
# -- return the number of results requested by `limit`.


class SearchRecallsBody(BaseModel):
    query: str

    limit: int = 10
    offset: int = 0


@app.post(
    f"{API_v1}/recall/search/smart",
    summary="Search for exact or very similar recall notices",
    description="Search for recall notices by product name, or using semantic search.",
)
def search_recalls(body: SearchRecallsBody):
    tracer = get_tracer("smart_search_recalls")
    
    with tracer.start_as_current_span("search_recalls") as span:
        # Add attributes to the span
        span.set_attribute("search.query", body.query)
        span.set_attribute("search.limit", body.limit)
        span.set_attribute("search.offset", body.offset)
        
        random_number = randint(0, 1)
        results: list[dict] = []
        
        span.set_attribute("search.database", "qdrant" if random_number == 0 else "milvus")
        
        # TODO: make these calls asynchronous, and then search_recalls itself.
        if random_number == 0:
            with tracer.start_as_current_span("qdrant_smart_search") as qdrant_span:
                qdrant_span.set_attribute("search.query", body.query)
                qdrant_span.set_attribute("search.limit", body.limit)
                results = use_qdrant_for_semantic_text_search(
                    body.query,
                    limit=body.limit,
                )
                qdrant_span.set_attribute("search.results_count", len(results))
        else:
            with tracer.start_as_current_span("milvus_smart_search") as milvus_span:
                milvus_span.set_attribute("search.query", body.query)
                milvus_span.set_attribute("search.limit", body.limit)
                results = use_milvus_for_semantic_text_search(
                    body.query,
                    limit=body.limit,
                )
                milvus_span.set_attribute("search.results_count", len(results))
        
        span.set_attribute("search.results_count", len(results))
        
        return JSONResponse(
            {
                "message": "Search successfully conducted.",
                "results": results,
            }
        )
