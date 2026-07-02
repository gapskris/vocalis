import os
import sys
import time
import subprocess
import requests
import urllib.parse
from multiprocessing import Process
import uvicorn
from loguru import logger
import redis

# Configuration
RAG_PORT = 8011
RAG_URL = f"http://127.0.0.1:{RAG_PORT}"
TEST_TENANT = "test_celery_tenant"
TEST_URL_TO_INGEST = "https://example.com"

# Ensure Redis works
try:
    r = redis.Redis(host='localhost', port=6379, db=0)
    r.ping()
except Exception as e:
    logger.error("Redis is not running. Please start Redis first.")
    sys.exit(1)

def start_rag_api():
    """Start the RAG API locally."""
    from main import app
    uvicorn.run(app, host="127.0.0.1", port=RAG_PORT, log_level="warning")

def verify_celery_flow():
    api_process = None
    worker_process = None
    
    try:
        logger.info("Starting RAG Service API on background process...")
        api_process = Process(target=start_rag_api)
        api_process.start()
        
        logger.info("Starting Celery Worker...")
        # Start celery with pool=solo which plays best natively on Windows
        worker_process = subprocess.Popen(
            [sys.executable, "-m", "celery", "-A", "worker", "worker", "--loglevel=info", "--pool=solo"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        # Wait for services to spin up
        logger.info("Waiting for services to initialize (15s)...")
        time.sleep(15)
        
        # 1. Submit Ingestion Task
        logger.info(f"Submitting URL ingestion task for: {TEST_URL_TO_INGEST}")
        
        headers = {"X-API-Key": "super-secret-key"}  # Matches core/config.py default
        data = {
            "url": TEST_URL_TO_INGEST,
            "tenant_id": TEST_TENANT,
            "dynamic": False
        }
        
        response = requests.post(f"{RAG_URL}/ingest_url", data=data, headers=headers)
        
        if response.status_code != 200:
            logger.error(f"Failed to submit task. HTTP {response.status_code}: {response.text}")
            return False
            
        result = response.json()
        task_id = result.get("task_id")
        
        if not task_id:
            logger.error("No task_id returned from API!")
            return False
            
        logger.success(f"Task successfully enqueued with ID: {task_id}")
        
        # 2. Poll Task Status
        max_attempts = 15
        poll_interval = 2
        
        for attempt in range(max_attempts):
            logger.info(f"Polling task status (Attempt {attempt+1}/{max_attempts})...")
            status_resp = requests.get(f"{RAG_URL}/task/{task_id}", headers=headers)
            
            if status_resp.status_code != 200:
                logger.error(f"Failed to poll task status. HTTP {status_resp.status_code}")
                return False
                
            status_data = status_resp.json()
            current_status = status_data.get("status")
            
            logger.info(f"Current Status: {current_status}")
            
            if current_status == "SUCCESS":
                logger.success("✅ Celery task completed successfully!")
                return True
            elif current_status == "FAILURE":
                logger.error(f"❌ Celery task failed: {status_data.get('error')}")
                return False
                
            time.sleep(poll_interval)
            
        logger.error("❌ Task timed out after polling.")
        return False
        
    finally:
        logger.info("Cleaning up processes...")
        if api_process and api_process.is_alive():
            api_process.terminate()
            api_process.join()
        if worker_process:
            worker_process.terminate()

if __name__ == "__main__":
    success = verify_celery_flow()
    sys.exit(0 if success else 1)
