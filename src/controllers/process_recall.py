from src.ai.google_ai import get_google_ai_client


def process_recall(query: str):
    client = get_google_ai_client()
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=query,
    )

    print(f"Response: {response.text}")
    pass
