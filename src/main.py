from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, HttpUrl, field_validator
from src.controllers.process_recall import process_recall
from src.data.postgres_db_utils import DB_POOL_APP_KEY, setup_pg_db
from asyncpg.pool import Pool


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


class CreateChatBody(BaseModel):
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
async def process_recall_notice(body: CreateChatBody):
    domain = body.url.host
    is_known_publisher = (
        domain in KNOWN_RECALL_PUBLISHERS and KNOWN_RECALL_PUBLISHERS[domain]
    )
    if not is_known_publisher:
        raise StarletteHTTPException(422, "Unrecognized recall publisher.")

    await process_recall(server_wide_values[DB_POOL_APP_KEY], str(body.url))
    return JSONResponse({"message": "Recall notice received."})


@app.get(f"{API_v1}/")
async def root():
    return {"message": "Hello World"}
