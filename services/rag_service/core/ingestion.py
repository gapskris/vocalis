from pathlib import Path
from loguru import logger
from .config import load_config, DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP
from .loaders import text_segments_from_file, segments_from_url
from .splitters import get_text_splitter, get_semantic_text_splitter
from .vector_store import get_qdrant_client, ensure_collection, add_hybrid_documents

def ingest(assistant: str, docs_dir: Path, config: dict):
    """Ingest documents from a directory."""
    docs = []
    chunk_size = config.get("chunk_size", DEFAULT_CHUNK_SIZE)
    chunk_overlap = config.get("chunk_overlap", DEFAULT_CHUNK_OVERLAP)
    
    for p in docs_dir.rglob("*"):
        if not p.is_file():
            continue
        try:
            file_docs = text_segments_from_file(p, chunk_size, chunk_overlap, config)
            docs.extend(file_docs)
            logger.info(f"[ingest] Loaded {len(file_docs)} chunks from {p}")
        except Exception as e:
            logger.warning(f"[ingest] Could not load {p}: {e}")
    
    if not docs:
        logger.warning("[ingest] No documents loaded for ingestion.")
        return
    
    # Get Qdrant config
    client = get_qdrant_client(config)
    qconf = config.get("qdrant", {})
    collection = qconf.get("collection")
    
    # Store
    try:
        ensure_collection(client, collection)
        add_hybrid_documents(client, collection, docs, assistant=assistant)
    except Exception as e:
        logger.error(f"[ingest] Error during ingestion: {e}")
        raise
    
    logger.info(f"[ingest] Ingested {len(docs)} document chunks for assistant '{assistant}' into Qdrant collection '{collection}'")

def index_html_page(url: str, assistant: str, config: dict = None):
    """Index an HTML page."""
    # Load (Standardized via loaders facade)
    docs = segments_from_url(url, config)
    
    # Split
    chunk_size = config.get("chunk_size", DEFAULT_CHUNK_SIZE) if config else DEFAULT_CHUNK_SIZE
    chunk_overlap = config.get("chunk_overlap", DEFAULT_CHUNK_OVERLAP) if config else DEFAULT_CHUNK_OVERLAP
    use_semantic = config.get("use_semantic", False) if config else False

    if use_semantic:
        logger.info(f"[index_html_page] Using Semantic Chunking for {url}")
        text_splitter = get_semantic_text_splitter()
    else:
        text_splitter = get_text_splitter(chunk_size, chunk_overlap)
        
    split_docs = text_splitter.split_documents(docs)
    
    # Store
    client = get_qdrant_client(config)
    qconf = config.get("qdrant", {})
    collection = qconf.get("collection")
    
    try:
        ensure_collection(client, collection)
        add_hybrid_documents(client, collection, split_docs, assistant=assistant)
    except Exception as e:
        logger.error(f"[index_html_page] Error during collection handling: {e}")
        raise
    
    logger.info(f"[index_html_page] Indexed {len(split_docs)} chunks from {len(docs)} docs from {url} for assistant '{assistant}' into Qdrant collection '{collection}'")
    return True

def refresh_job(assistant: str, docs_dir: Path):
    """Refresh ingestion job for an assistant."""
    config = load_config(assistant)
    ingest(assistant, docs_dir, config)
