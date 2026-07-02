from typing import List
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, SparseVectorParams, Distance, PointStruct, SparseIndexParams
from langchain_core.documents import Document
from loguru import logger
import hashlib

from .models import ollama_embed, get_sparse_model
from .config import DEFAULT_DENSE_DIMENSION as DENSE_DIM

def get_qdrant_client(config: dict) -> QdrantClient:
    """Get QdrantClient from config."""
    qconf = config.get("qdrant", {})
    host = qconf.get("host", "localhost")
    port = qconf.get("port", 6333)
    return QdrantClient(host=host, port=port)

def ensure_collection(client: QdrantClient, collection_name: str):
    """Ensure Qdrant collection exists with Hybrid Schema (Dense + Sparse)."""
    try:
        if not client.collection_exists(collection_name):
            logger.info(f"[vector_store] Creating hybrid collection '{collection_name}' with {DENSE_DIM}d dense vectors...")
            from qdrant_client.models import ScalarQuantization, ScalarType, ScalarQuantizationConfig
            client.create_collection(
                collection_name=collection_name,
                vectors_config={
                    "dense": VectorParams(size=DENSE_DIM, distance=Distance.COSINE)
                },
                sparse_vectors_config={
                    "sparse": SparseVectorParams(index=SparseIndexParams(on_disk=True))
                },
                quantization_config=ScalarQuantization(
                    scalar=ScalarQuantizationConfig(
                        type=ScalarType.INT8,
                        quantile=0.99,
                        always_ram=True
                    )
                )
            )
    except Exception as e:
        logger.error(f"[vector_store] Error ensuring collection {collection_name}: {e}")
        raise

def add_hybrid_documents(client: QdrantClient, collection_name: str, docs: List[Document], assistant: str = None, batch_size: int = 64):
    """Ingest documents with both Dense (Ollama) and Sparse (FastEmbed) vectors, tagged by assistant."""
    if not docs:
        return
        
    ensure_collection(client, collection_name)
    logger.info(f"[hybrid_ingest] Processing {len(docs)} documents for assistant '{assistant}'...")
    sparse_model = get_sparse_model()
    
    from .cache import embedding_cache
    total_batches = (len(docs) + batch_size - 1) // batch_size
    
    for i in range(0, len(docs), batch_size):
        batch_docs = docs[i:i+batch_size]
        batch_texts = [d.page_content for d in batch_docs]
        
        dense_embeddings = [None] * len(batch_texts)
        missing_indices = []
        missing_texts = []
        
        for idx, text in enumerate(batch_texts):
            cached_vector = embedding_cache.get(text)
            if cached_vector:
                dense_embeddings[idx] = cached_vector
            else:
                missing_indices.append(idx)
                missing_texts.append(f"search_document: {text}")
        
        if missing_texts:
            logger.info(f"[hybrid_ingest] Embedding batch {i//batch_size + 1}/{total_batches}...")
            new_embeddings = ollama_embed.embed_documents(missing_texts)
            for idx, vector in zip(missing_indices, new_embeddings):
                # Matryoshka Reduction: Truncate to DENSE_DIM
                truncated_vector = vector[:DENSE_DIM]
                dense_embeddings[idx] = truncated_vector
                embedding_cache.set(batch_texts[idx], vector) 
        
        # Ensure all vectors are truncated
        dense_embeddings = [v[:DENSE_DIM] if len(v) > DENSE_DIM else v for v in dense_embeddings]
        sparse_embeddings = list(sparse_model.embed(batch_texts))
        
        points = []
        for j, doc in enumerate(batch_docs):
            dense = dense_embeddings[j]
            sparse = sparse_embeddings[j]
            
            metadata = doc.metadata.copy()
            if assistant:
                metadata["assistant"] = assistant
            
            payload = {
                "page_content": doc.page_content,
                "metadata": metadata,
                "assistant": assistant
            }
            
            # Shift: Include source and data_source_id in hash to prevent global collisions 
            # for identical text segments in different files.
            source_tag = metadata.get("source", "global")
            ds_tag = metadata.get("data_source_id", "none")
            id_input = f"{assistant or 'global'}:{source_tag}:{ds_tag}:{doc.page_content}"
            point_id = hashlib.md5(id_input.encode()).hexdigest()
            
            points.append(PointStruct(
                id=point_id,
                vector={
                    "dense": dense,
                    "sparse": sparse.as_object() 
                },
                payload=payload
            ))
            
        client.upsert(collection_name=collection_name, points=points)

def delete_points_by_datasource(client: QdrantClient, collection_name: str, data_source_id: int = None, source_name: str = None):
    """Delete points from Qdrant associated with a data source ID or source name."""
    from qdrant_client.models import Filter, FieldCondition, MatchValue
    conditions = []
    if data_source_id:
        conditions.append(FieldCondition(key="metadata.data_source_id", match=MatchValue(value=data_source_id)))
    if source_name:
        conditions.append(FieldCondition(key="metadata.source", match=MatchValue(value=source_name)))
        
    if not conditions:
        return
        
    filter_obj = Filter(should=conditions)
    client.delete(collection_name=collection_name, points_selector=filter_obj)
