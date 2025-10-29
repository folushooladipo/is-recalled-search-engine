from typing import Optional
from src.ai.get_embedding_for_text import get_embedding_for_text
from src.data.milvus_db_utils import get_milvus_collection


def use_milvus_for_semantic_text_search(
    query: str,
    limit: Optional[int] = 5,
):
    embedding_for_query = get_embedding_for_text(query)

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

    return search_results_as_dicts
