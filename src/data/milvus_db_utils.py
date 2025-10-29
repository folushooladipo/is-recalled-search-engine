from pymilvus import (
    connections,
    Collection,
    FieldSchema,
    CollectionSchema,
    DataType,
    utility,
)
from typing import Union
from src.util.constants import DEFAULT_VECTOR_DIMENSION
from src.util.get_env_var import get_env_var


MILVUS_HOST = get_env_var("MILVUS_HOST")
MILVUS_PORT = get_env_var("MILVUS_PORT")
MILVUS_COLLECTION_NAME = "recall_collection"
MILVUS_DIM = DEFAULT_VECTOR_DIMENSION

client_container: dict[str, Union[Collection | None]] = {"milvus_collection": None}


def __init_client__():
    connections.connect(alias="default", host=MILVUS_HOST, port=MILVUS_PORT)

    # Create collection if it doesn't exist
    if not utility.has_collection(MILVUS_COLLECTION_NAME):
        # Define the schema for the collection
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="vector_representation", dtype=DataType.FLOAT_VECTOR, dim=MILVUS_DIM),
            FieldSchema(name="product_name", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(
                name="product_manufacturer", dtype=DataType.VARCHAR, max_length=255
            ),
            FieldSchema(
                name="recall_summary", dtype=DataType.VARCHAR, max_length=65535
            ),
            FieldSchema(
                name="recall_description", dtype=DataType.VARCHAR, max_length=65535
            ),
            FieldSchema(name="recall_url", dtype=DataType.VARCHAR, max_length=255),
            FieldSchema(name="recall_date", dtype=DataType.VARCHAR, max_length=50),
            FieldSchema(
                name="product_categories", dtype=DataType.VARCHAR, max_length=65535
            ),
        ]

        schema = CollectionSchema(
            fields=fields, description="Recall notices collection"
        )
        collection = Collection(name=MILVUS_COLLECTION_NAME, schema=schema)

        # Create index for vector field
        index_params = {
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 128},
        }
        collection.create_index(field_name="vector_representation", index_params=index_params)
        collection.load()

        client_container["milvus_collection"] = collection
    else:
        # Get existing collection
        collection = Collection(MILVUS_COLLECTION_NAME)
        collection.load()
        client_container["milvus_collection"] = collection


def get_milvus_collection() -> Collection:
    if client_container["milvus_collection"] is None:
        __init_client__()

    return client_container["milvus_collection"]


def close_milvus_connection():
    if client_container["milvus_collection"] is not None:
        client_container["milvus_collection"].release()
        connections.disconnect("default")
        client_container["milvus_collection"] = None
