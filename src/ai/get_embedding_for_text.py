from src.ai.google_ai import get_google_ai_client
from src.util.constants import DEFAULT_VECTOR_DIMENSION


def get_embedding_for_text(text_to_embed: str):
    google_client = get_google_ai_client()

    embedding_response = google_client.models.embed_content(
        model="gemini-embedding-001",
        contents=text_to_embed,
        config={
            # "auto_truncate": False, # NOT supported in Gemini models.
            "output_dimensionality": DEFAULT_VECTOR_DIMENSION,
            "task_type": "SEMANTIC_SIMILARITY",
        },
    )

    return (
        embedding_response.embeddings[0].values
        if embedding_response.embeddings is not None
        and len(embedding_response.embeddings) > 0
        else []
    )
