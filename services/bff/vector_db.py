from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from core.config import settings

QDRANT_URL = settings.QDRANT_URL
client = QdrantClient(url=QDRANT_URL)

def get_collection_name(tenant_id: int) -> str:
    return f"tenant_{tenant_id}"

def ensure_collection(tenant_id: int, vector_size: int = 768):
    collection_name = get_collection_name(tenant_id)
    try:
        client.get_collection(collection_name)
    except:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )

