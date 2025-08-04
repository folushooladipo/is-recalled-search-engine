from typing import Optional
from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, HttpUrl, field_validator
from src.controllers.process_recall import process_recall
from src.data.postgres_db_utils import DB_POOL_APP_KEY, setup_pg_db
from asyncpg.pool import Pool
from src.controllers.get_recalls import get_recall_notices


server_wide_values: dict[str, any] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # NOTE: ALL code before the `yield` further below wil run at startup
    # before any requests are received.
    print("##### Running startup functions #####")
    db_connection_pool: Pool = await setup_pg_db()
    server_wide_values[DB_POOL_APP_KEY] = db_connection_pool

    # NOTE: ALL code after this `yield` is run on shutdown after
    # handling any requests it was sent.
    yield
    print("##### Executing shutdown functions #####")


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
    status_code=204,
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

    await process_recall(server_wide_values[DB_POOL_APP_KEY], str(body.url))
    return JSONResponse({"message": "Recall notice received."})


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
