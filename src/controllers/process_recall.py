from src.ai.google_ai import get_google_ai_client
from fastapi.responses import JSONResponse
import json

import aiohttp
from html2text import html2text

from src.data.cassandra_db_utils import get_session_for_recall_data_keyspace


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


async def process_recall(url: str):
    # TODO: don't do anything if a recall with this same URL exists in the DB.
    google_client = get_google_ai_client()
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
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

    db_session = get_session_for_recall_data_keyspace()

    product_categories = ai_json_response["product_categories"]
    stringified_product_categories = (
        ",".join(product_categories)
        if product_categories is list
        else str(product_categories)
    )

    query = """
INSERT INTO recall_notice (id, created_at, product_name, product_manufacturer, product_categories, recall_date, recall_publisher, recall_summary, recall_description, original_recall_url, original_recall_as_markdown)
VALUES (uuid(), toTimestamp(now()), %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""
    db_session.execute(
        query,
        [
            ai_json_response["product_name"],
            ai_json_response["product_manufacturer"],
            stringified_product_categories,
            ai_json_response["recall_date"],
            ai_json_response["recall_publisher"],
            ai_json_response["recall_summary"],
            ai_json_response["recall_description"],
            url,
            md,
        ],
    )
