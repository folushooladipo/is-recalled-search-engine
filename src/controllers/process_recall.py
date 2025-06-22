from src.ai.google_ai import get_google_ai_client
import aiohttp
from html2text import html2text


RECALL_EXTRACTION_PROMPT_PREFIX = """
From the text delimited with three backticks below, extract the following information. Return your answer in JSON.

- The name of the product that was recalled. Call this product_name.
- The date of the recall. Call this recall_date.
- Who/what organization issued the recall. Call this recall_publisher.
- The product categories of the recalled product. Return this as a list of strings. Call this product_categories.
- A brief, 2-sentence explanation of why the recall was issued. Call this recall_summary.
- An explanation that's a bit longer and contains details about the recall notice. Call this recall summary.
"""


# TODO: set up and use Cassandra to store the recall notices.
async def process_recall(url: str):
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

    print(f"Response:\n{response.text}\n")
