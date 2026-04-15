from typing import Optional
from opentelemetry import trace
from src.ai.get_embedding_for_text import get_embedding_for_text
from src.data.qdrant_db_utils import get_qdrant_client, QDRANT_COLLECTION_NAME

tracer = trace.get_tracer(__name__)


def use_qdrant_for_semantic_text_search(
    query: str,
    limit: Optional[int] = 5,
):
    with tracer.start_as_current_span("qdrant_get_embedding") as embedding_span:
        embedding_span.set_attribute("embedding.text_length", len(query))
        embedding_for_query = get_embedding_for_text(query)
        embedding_span.set_attribute("embedding.dimension", len(embedding_for_query))

    with tracer.start_as_current_span("qdrant_vector_search") as search_span:
        search_span.set_attribute("vector_db", "qdrant")
        search_span.set_attribute("search.limit", limit)
        search_span.set_attribute("search.score_threshold", 0.75)
        search_span.set_attribute("search.collection_name", QDRANT_COLLECTION_NAME)
        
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
        
        search_span.set_attribute("search.results_count", len(search_results_as_dicts))

    return search_results_as_dicts
