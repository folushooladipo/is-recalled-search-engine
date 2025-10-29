from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams
from typing import Union

from src.util.constants import DEFAULT_VECTOR_DIMENSION


QDRANT_DB_PATH = ".vector_db/qdrant"
QDRANT_COLLECTION_NAME = "recall_collection"

client_container: dict[str, Union[QdrantClient | None]] = {"qdrant_client": None}


def __init_client__():
    # Initialize a Qdrant Client
    qdrant_client = QdrantClient(path=QDRANT_DB_PATH)
    client_container["qdrant_client"] = qdrant_client

    # Create collection if it doesn't exist
    try:
        qdrant_client.get_collection(QDRANT_COLLECTION_NAME)
    except Exception:
        # Collection doesn't exist, create it
        qdrant_client.create_collection(
            collection_name=QDRANT_COLLECTION_NAME,
            vectors_config=VectorParams(
                size=DEFAULT_VECTOR_DIMENSION, distance=Distance.COSINE
            ),
        )


def get_qdrant_client() -> QdrantClient:
    if client_container["qdrant_client"] is None:
        __init_client__()

    return client_container["qdrant_client"]
