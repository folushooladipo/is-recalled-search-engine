from typing import Optional
from src.ai.get_embedding_for_text import get_embedding_for_text
from src.data.qdrant_db_utils import get_qdrant_client, QDRANT_COLLECTION_NAME


def use_qdrant_for_semantic_text_search(
    query: str,
    limit: Optional[int] = 5,
):
    embedding_for_query = get_embedding_for_text(query)

    qdrant_client = get_qdrant_client()

    search_results = qdrant_client.search(
        collection_name=QDRANT_COLLECTION_NAME,
        query_vector=embedding_for_query,
        score_threshold=0.75,
        limit=limit,
    )

    search_results_as_dicts = list(
        map(lambda result: result.model_dump(), search_results)
    )

    return search_results_as_dicts
