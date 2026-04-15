from typing import Optional
from opentelemetry import trace
from src.ai.get_embedding_for_text import get_embedding_for_text
from src.data.milvus_db_utils import get_milvus_collection

tracer = trace.get_tracer(__name__)


def use_milvus_for_semantic_text_search(
    query: str,
    limit: Optional[int] = 5,
):
    with tracer.start_as_current_span("milvus_get_embedding") as embedding_span:
        embedding_span.set_attribute("embedding.text_length", len(query))
        embedding_for_query = get_embedding_for_text(query)
        embedding_span.set_attribute("embedding.dimension", len(embedding_for_query))

    with tracer.start_as_current_span("milvus_vector_search") as search_span:
        search_span.set_attribute("vector_db", "milvus")
        search_span.set_attribute("search.limit", limit)
        search_span.set_attribute("search.metric_type", "COSINE")
        
        collection = get_milvus_collection()

        # Build search parameters
        search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}

        # Perform vector search
        results = collection.search(
            data=[embedding_for_query],
            anns_field="vector_representation",
            param=search_params,
            limit=limit,
            output_fields=[
                "product_name",
                "product_manufacturer",
                "recall_summary",
                "recall_description",
                "recall_url",
                "recall_date",
                "product_categories",
            ],
        )

        # Convert results to list of dictionaries
        search_results_as_dicts = []
        for hits in results:
            for hit in hits:
                result_dict = {
                    "id": hit.id,
                    "score": hit.score,
                    "payload": {
                        "product_name": hit.entity.get("product_name"),
                        "product_manufacturer": hit.entity.get("product_manufacturer"),
                        "recall_summary": hit.entity.get("recall_summary"),
                        "recall_description": hit.entity.get("recall_description"),
                        "recall_url": hit.entity.get("recall_url"),
                        "recall_date": hit.entity.get("recall_date"),
                        "product_categories": hit.entity.get("product_categories"),
                    },
                }
                search_results_as_dicts.append(result_dict)
        
        search_span.set_attribute("search.results_count", len(search_results_as_dicts))

    return search_results_as_dicts
