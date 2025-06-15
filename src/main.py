from fastapi import FastAPI
from pydantic import BaseModel
from src.controllers.process_recall import process_recall

app = FastAPI(
    title="is-recalled Backend", version="1.0.0", description="Backend for is-recalled"
)

API_v1 = "/api/v1"

class CreateChatBody(BaseModel):
    query: str | None = None

@app.post(
    f"{API_v1}/recall",
    status_code=204,
    summary="Process a recall notice",
    description="Process a recall notice from a reputable organization.",
)
async def recall(body: CreateChatBody):
    if not body.query:
        return {"message": "Query is required"}
    process_recall(body.query)
    return {"message": "Recall saved"}


@app.get(f"{API_v1}/")
async def root():
    return {"message": "Hello World"}
