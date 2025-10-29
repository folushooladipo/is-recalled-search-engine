from src.ai.get_embedding_for_text import get_embedding_for_text
from src.ai.google_ai import get_google_ai_client
from fastapi.responses import JSONResponse
from datetime import date
import json
from asyncpg.pool import Pool
import aiohttp
from html2text import html2text
from src.data.qdrant_db_utils import get_qdrant_client
from src.data.milvus_db_utils import get_milvus_collection
from src.util.filter_utm_query_params import filter_utm_query_params
from qdrant_client.models import PointStruct


RECALL_EXTRACTION_PROMPT_PREFIX = """
From the text delimited with three backticks below, extract the following information. Return your answer in a simple JSON object without any markdown decoration.

- The name of the product that was recalled. Call this product_name.
- The name of the product's manufacturer. Call this product_manufacturer.
- The date of the recall in ISO-8601 standard. Call this recall_date.
- Who/what organization issued the recall. Call this recall_publisher.
- The product categories of the recalled product. Return this as a list of strings. Call this product_categories.
- A brief, 2-sentence explanation of why the recall was issued. Call this recall_summary.
- An explanation that's a bit longer and contains details about the recall notice. Call this recall_description.
"""


async def process_recall(db_connection_pool: Pool, url: str):
    # TODO: don't do anything if a recall with this same URL exists in the DB.
    google_client = get_google_ai_client()
    cleaned_url = filter_utm_query_params(url)
    # TODO: try this data extraction step 2-3 tines before returning a 500 error.
    async with aiohttp.ClientSession() as session:
        async with session.get(cleaned_url) as response:
            html_response = await response.text()
            md = html2text(html=html_response)

            prompt = f"""
{RECALL_EXTRACTION_PROMPT_PREFIX}

```
{md}
```
"""

            response = google_client.models.generate_content(
                model="gemini-2.0-flash",
                contents=f"{prompt}",
            )

    ai_text_response = response.text.replace("```json", "").replace("\n```", "")
    ai_json_response = {}
    try:
        ai_json_response = json.loads(ai_text_response)
    except json.JSONDecodeError as e:
        print(f"Failed to parse LLM's response as JSON because: {e}")
        return JSONResponse({"error": "Internal server error"}, status_code=500)

    product_categories = ai_json_response["product_categories"]
    recall_date = date.fromisoformat(ai_json_response["recall_date"])
    stringified_product_categories = json.dumps(product_categories)

    async with db_connection_pool.acquire() as connection:
        query = """
INSERT INTO recall_notice (product_name, product_manufacturer, product_categories, recall_date, recall_publisher, recall_summary, recall_description, original_recall_url, original_recall_as_markdown)
VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
"""
        await connection.execute(
            query,
            ai_json_response["product_name"],
            ai_json_response["product_manufacturer"],
            stringified_product_categories,
            recall_date,
            ai_json_response["recall_publisher"],
            ai_json_response["recall_summary"],
            ai_json_response["recall_description"],
            cleaned_url,
            md,
        )

    # Store embedding vector in Qdrant with metadata
    qdrant_client = get_qdrant_client()
    point_id = qdrant_client.count("recall_collection").count + 1

    embedding_for_md = get_embedding_for_text(md)

    qdrant_client.upsert(
        collection_name="recall_collection",
        points=[
            PointStruct(
                id=point_id,
                vector=embedding_for_md,
                payload={
                    "product_name": ai_json_response["product_name"],
                    "product_manufacturer": ai_json_response["product_manufacturer"],
                    "recall_summary": ai_json_response["recall_summary"],
                    "recall_description": ai_json_response["recall_description"],
                    "recall_url": cleaned_url,
                    "recall_date": ai_json_response["recall_date"],
                    "product_categories": product_categories,
                },
            )
        ],
    )

    # Store embedding vector in Milvus with metadata
    milvus_collection = get_milvus_collection()

    milvus_data = [
        [embedding_for_md],  # vector
        [ai_json_response["product_name"]],  # product_name
        [ai_json_response["product_manufacturer"]],  # product_manufacturer
        [ai_json_response["recall_summary"]],  # recall_summary
        [ai_json_response["recall_description"]],  # recall_description
        [cleaned_url],  # recall_url
        [ai_json_response["recall_date"]],  # recall_date
        [json.dumps(product_categories)],  # product_categories (as JSON string)
    ]
    
    milvus_collection.insert(milvus_data)
    milvus_collection.flush()

    # TODO: Randomly choose between Qdrant and Milvus, and store in Postgres the vector DB where a recall's embedding is stored.
