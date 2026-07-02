import os
import json
import csv
from pathlib import Path
from loguru import logger
from worker import app
from typing import List, Dict

@app.task(name="tasks.products.process_products_task", bind=True, max_retries=3)
def process_products_task(self, file_path: str, tenant_id: str, bot_name: str = None, data_source_id: int = None):
    """
    Celery task to ingest structured product data from CSV or JSON.
    Each item is indexed as a single document with specific metadata for AI Discovery.
    """
    try:
        logger.info(f"🛒 [Celery: process_products] Starting product ingestion for: {file_path} | Tenant: {tenant_id}")
        
        import indexer
        from core.db import update_datasource_status
        from langchain_core.documents import Document
        
        config = indexer.load_config(tenant_id)
        suffix = Path(file_path).suffix.lower()
        
        products: List[Dict] = []
        
        # 1. Parse File
        if suffix == '.csv':
            with open(file_path, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                products = [row for row in reader]
        elif suffix == '.json':
            with open(file_path, mode='r', encoding='utf-8') as f:
                data = json.load(f)
                products = data if isinstance(data, list) else [data]
        else:
            raise ValueError(f"Unsupported product file format: {suffix}")

        if not products:
            error_msg = "The uploaded file contains no product data."
            if data_source_id:
                update_datasource_status(data_source_id, "failed", error_msg)
            return {"status": "error", "message": error_msg}

        # 2. Convert to LangChain Documents with Metadata
        docs = []
        for p in products:
            # Construct a rich searchable content string
            content = f"Product: {p.get('name', 'Unknown')}\nDescription: {p.get('description', '')}\nFeatures: {p.get('features', '')}"
            
            # Map structured fields to metadata
            metadata = {
                "source": os.path.basename(file_path),
                "is_product": True,
                "product_id": p.get("product_id", p.get("id", "temp_id")),
                "price": float(p.get("price", 0.0)),
                "currency": p.get("currency", "USD"),
                "image_url": p.get("image_url", ""),
                "category": p.get("category", "General")
            }
            if bot_name: metadata["bot_name"] = bot_name
            if data_source_id: metadata["data_source_id"] = data_source_id
            
            docs.append(Document(page_content=content, metadata=metadata))

        # 3. Ingest to Vector DB (No Chunking)
        client = indexer.get_qdrant_client(config)
        collection = os.getenv("QDRANT_COLLECTION", "nomic_hybrid")
        indexer.ensure_collection(client, collection)
        
        indexer.add_hybrid_documents(client, collection, docs, assistant=tenant_id)
        
        if data_source_id:
            update_datasource_status(data_source_id, "completed")
            
        logger.info(f"✅ [Celery: process_products] Successfully ingested {len(docs)} products.")
        return {"status": "success", "products_processed": len(docs)}

    except Exception as e:
        logger.error(f"❌ [Celery: process_products] Task failed: {e}")
        if data_source_id:
            from core.db import update_datasource_status
            update_datasource_status(data_source_id, "failed", str(e))
        raise self.retry(exc=e, countdown=2 ** self.request.retries * 5)
        
    finally:
        if os.path.exists(file_path):
            os.unlink(file_path)
