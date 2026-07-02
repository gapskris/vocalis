import os
import json
import hashlib
import re
from pathlib import Path
from loguru import logger
from worker import app

def calculate_file_hash(path: Path) -> str:
    """Calculates the SHA-256 hash of a file on disk."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()

def extract_legal_metadata(text: str) -> dict:
    """Heuristic extractor for legal document versioning metadata."""
    meta = {}
    sample = text[:2000]
    
    # 1. Version pattern: e.g. "Version 1.2" or "v2.0"
    ver_match = re.search(r"(?i)\b(?:version|v)[\s.]*(\d+(?:\.\d+)*)\b", sample)
    if ver_match:
        meta["version"] = ver_match.group(1)
        
    # 2. Effective date: e.g. "Effective Date: January 1, 2026"
    date_match = re.search(r"(?i)effective\s+date\s*[:\-]?\s*([a-zA-Z0-9\s,/\-]+)", sample)
    if date_match:
        date_str = date_match.group(1).strip()
        date_str = date_str.split("\n")[0].strip()
        meta["effective_date"] = date_str
        
    # 3. Status
    if re.search(r"(?i)\b(obsolete|superseded|draft|archived)\b", sample):
        meta["status"] = "obsolete"
    else:
        meta["status"] = "active"
        
    return meta

@app.task(name="tasks.ingestion.process_document_task", bind=True, max_retries=3)
def process_document_task(self, file_path: str, tenant_id: str, bot_name: str, extra_metadata: str = None, data_source_id: int = None):
    """
    Celery task to handle async document processing, chunking, embedding, and vector DB ingestion.
    Replaces the in-memory FastAPI BackgroundTask.
    """
    try:
        logger.info(f"[Celery: process_document] Starting ingestion for file: {file_path} into tenant: {tenant_id}")
        
        # 1. Imports inside task to prevent circular worker load issues
        import indexer
        from core.db import update_datasource_status
        
        parsed_extra = {}
        if extra_metadata:
            try:
                parsed_extra = json.loads(extra_metadata)
            except Exception as e:
                logger.error(f"[Celery] Failed to parse extra_metadata: {e}")

        # Check if the file is a DICOM file (.dcm or .dicom) or a standard image (.png, .jpg, .jpeg)
        ext = Path(file_path).suffix.lower()
        if ext in (".dcm", ".dicom", ".png", ".jpg", ".jpeg"):
            deidentify_pixels = True
            if parsed_extra and "deidentify_pixels" in parsed_extra:
                val = parsed_extra["deidentify_pixels"]
                if isinstance(val, str):
                    deidentify_pixels = val.lower() == "true"
                elif isinstance(val, bool):
                    deidentify_pixels = val
            
            logger.info(f"[Celery: deidentification] Processing image/DICOM file: {file_path} (deidentify_pixels={deidentify_pixels})")
            
            if ext in (".dcm", ".dicom"):
                import pydicom
                from deid_pipeline.dicom_utils import load_dicom, save_dicom, deidentify_metadata
                
                try:
                    ds = load_dicom(str(file_path))
                    if deidentify_pixels:
                        from deid_pipeline.pipeline import DeidentifyDicom
                        deidentifier = DeidentifyDicom()
                        ds = deidentifier.process_dataset(ds)
                    else:
                        ds = deidentify_metadata(ds)
                    
                    save_dicom(ds, str(file_path))
                    logger.info(f"[Celery: deidentification] Successfully de-identified DICOM file: {file_path}")
                except Exception as dicom_err:
                    logger.error(f"[Celery: deidentification] Error de-identifying DICOM {file_path}: {dicom_err}")
            else:
                if deidentify_pixels:
                    from deid_pipeline.pipeline import DeidentifyDicom
                    from PIL import Image
                    import numpy as np
                    
                    try:
                        img = Image.open(file_path)
                        orig_format = img.format or "PNG"
                        img_arr = np.array(img)
                        
                        deidentifier = DeidentifyDicom()
                        redacted_arr = deidentifier.process_frame(img_arr)
                        
                        redacted_img = Image.fromarray(redacted_arr)
                        redacted_img.save(file_path, format=orig_format)
                        logger.info(f"[Celery: deidentification] Successfully redacted standard image file: {file_path}")
                    except Exception as img_err:
                        logger.error(f"[Celery: deidentification] Error redacting standard image {file_path}: {img_err}")

        config = indexer.load_config(tenant_id)
        chunk_size = config.get("chunk_size", indexer.DEFAULT_CHUNK_SIZE)
        chunk_overlap = config.get("chunk_overlap", indexer.DEFAULT_CHUNK_OVERLAP)

        # 2. Extract and Chunk
        docs = indexer.text_segments_from_file(Path(file_path), chunk_size, chunk_overlap, config)
        if not docs:
            error_msg = "No text content could be extracted from the file."
            if data_source_id:
                update_datasource_status(data_source_id, "failed", error_msg)
            return {"status": "error", "message": error_msg}

        # Check if we need to scrub text for healthcare compliance
        from core.db import get_bot_vertical_and_category
        vertical, category = get_bot_vertical_and_category(tenant_id, bot_name)
        if vertical == "healthcare" or category == "medical":
            logger.info(f"[Celery: deidentification] Scrubbing text PHI in extracted documents for medical bot: {bot_name}")
            from deid_pipeline.text_scrubber import TextDeidentifier
            scrubber = TextDeidentifier()
            for doc in docs:
                doc.page_content = scrubber.scrub_text(doc.page_content)

        # Check if we need to extract legal metadata (Task 2.2)
        legal_meta = {}
        if (vertical == "legal" or category == "legal") and docs:
            sample_text = "\n".join([doc.page_content for doc in docs[:3]])
            legal_meta = extract_legal_metadata(sample_text)
            logger.info(f"[Celery: legal] Extracted metadata: {legal_meta}")

        # 3. Apply Metadata (ABAC, Bot Name, Source)
        try:
            file_hash = calculate_file_hash(Path(file_path))
        except Exception as hash_err:
            logger.error(f"[Celery] Failed to calculate file hash: {hash_err}")
            file_hash = None

        for doc in docs:
            doc.metadata["source"] = os.path.basename(file_path)
            if file_hash:
                doc.metadata["source_hash"] = file_hash
            if bot_name:
                doc.metadata["bot_name"] = bot_name
            if data_source_id:
                doc.metadata["data_source_id"] = data_source_id
            if parsed_extra:
                doc.metadata.update(parsed_extra)
            if legal_meta:
                for k, v in legal_meta.items():
                    if k not in doc.metadata:
                        doc.metadata[k] = v

        # 4. Ingest to Vector DB
        client = indexer.get_qdrant_client(config)
        collection = config.get("qdrant", {}).get("collection", tenant_id)
        indexer.ensure_collection(client, collection)
        
        indexer.add_hybrid_documents(client, collection, docs, assistant=tenant_id)
        
        if data_source_id:
            update_datasource_status(data_source_id, "completed")
            
        logger.info(f"[Celery: process_document] Successfully ingested {len(docs)} chunks.")
        return {"status": "success", "chunks_processed": len(docs)}

    except Exception as e:
        logger.error(f"[Celery: process_document] Task failed: {e}")
        if data_source_id:
            from core.db import update_datasource_status
            update_datasource_status(data_source_id, "failed", str(e))
        
        # Retry with exponential backoff (starting at ~10s)
        raise self.retry(exc=e, countdown=2 ** self.request.retries * 5)
        
    finally:
        # 5. Clean up the temporary file created by the API endpoint
        if os.path.exists(file_path):
            os.unlink(file_path)

@app.task(name="tasks.ingestion.process_url_task", bind=True, max_retries=3)
def process_url_task(self, url: str, tenant_id: str, bot_name: str, dynamic: bool = False, extra_metadata: str = None, data_source_id: int = None):
    """
    Celery task to handle async URL scraping, chunking, and database ingestion.
    """
    try:
        logger.info(f"[Celery: process_url] Starting ingestion for URL: {url} into tenant: {tenant_id}")
        
        import indexer
        from core.db import update_datasource_status
        from core.loaders import segments_from_url
        
        config = indexer.load_config(tenant_id)
        
        # 1. Scrape & Chunk
        docs = segments_from_url(url, config, force_dynamic=dynamic)
        if not docs:
            error_msg = "No content could be extracted from the provided URL."
            if data_source_id:
                update_datasource_status(data_source_id, "failed", error_msg)
            return {"status": "error", "message": error_msg}

        # 2. Apply Metadata
        parsed_extra = {}
        if extra_metadata:
            try:
                parsed_extra = json.loads(extra_metadata)
            except Exception as e:
                logger.error(f"[Celery] Failed to parse extra_metadata: {e}")

        for doc in docs:
            doc.metadata["source"] = url
            if bot_name:
                doc.metadata["bot_name"] = bot_name
            if data_source_id:
                doc.metadata["data_source_id"] = data_source_id
            if parsed_extra:
                doc.metadata.update(parsed_extra)

        # 3. Ingest to Vector DB
        client = indexer.get_qdrant_client(config)
        collection = config.get("qdrant", {}).get("collection", tenant_id)
        indexer.ensure_collection(client, collection)
        
        indexer.add_hybrid_documents(client, collection, docs, assistant=tenant_id)
        
        if data_source_id:
            # Get the page title extracted by the loader
            page_title = next((doc.metadata.get("title") for doc in docs if doc.metadata.get("title")), None)
            update_datasource_status(data_source_id, "completed", source_name=page_title)
            
        logger.info(f"[Celery: process_url] Successfully ingested {len(docs)} chunks.")
        return {"status": "success", "chunks_processed": len(docs), "title": page_title}

    except Exception as e:
        logger.error(f"[Celery: process_url] Task failed: {e}")
        if data_source_id:
            from core.db import update_datasource_status
            update_datasource_status(data_source_id, "failed", str(e))
        raise self.retry(exc=e, countdown=2 ** self.request.retries * 5)
