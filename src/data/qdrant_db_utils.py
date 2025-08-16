from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams


QDRANT_DB_PATH = ".vector_db/qdrant"
QDRANT_COLLECTION_NAME = "recall_collection"

qdrant_client = QdrantClient(path=QDRANT_DB_PATH)

# Create collection if it doesn't exist
try:
    qdrant_client.get_collection(QDRANT_COLLECTION_NAME)
except Exception:
    # Collection doesn't exist, create it
    qdrant_client.create_collection(
        collection_name=QDRANT_COLLECTION_NAME,
        vectors_config=VectorParams(size=768, distance=Distance.COSINE),
    )

def get_qdrant_client():
    return qdrant_client
