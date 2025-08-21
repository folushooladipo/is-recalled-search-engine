from typing import Optional
from src.ai.get_embedding_for_text import get_embedding_for_text
from src.data.qdrant_db_utils import get_qdrant_client, QDRANT_COLLECTION_NAME
from qdrant_client.models import Filter, FieldCondition, MatchText


def use_text_to_search_semantically(
    query: str,
    product_name: Optional[str] = "",
    # TODO
    product_manufacturer: Optional[str] = "",
    limit: Optional[int] = 5,
):
    embedding_for_query = get_embedding_for_text(query)

    qdrant_client = get_qdrant_client()

    query_filter: Filter | None = None
    if product_name is not None and len(product_name) > 0:
        query_filter = Filter(
            should=[FieldCondition(key="product_name", match=MatchText(text=product_name))]
        )

    search_results = qdrant_client.search(
        collection_name=QDRANT_COLLECTION_NAME,
        query_vector=embedding_for_query,
        # query_filter=query_filter,
        score_threshold=0.75,
        limit=limit,
    )

    search_results_as_dicts = list(map(lambda result: result.model_dump(), search_results))

    return search_results_as_dicts
