import os
from celery import Celery

# Redis configuration from environment or defaults (matches docker-compose pattern)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6389/0")

# Initialize Celery app
# - broker: Where tasks are held before workers pick them up
# - backend: Where the result/status of tasks are stored for querying
app = Celery(
    'rag_tasks',
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=['tasks.ingestion'] # Tasks module we will create next
)

# Optional Configuration tailored for long-running RAG tasks
app.conf.update(
    task_serializer='json',
    accept_content=['json'],  # Ignore other content types
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    
    # We expect RAG tasks (PDF parsing, embedding generation) to take a while.
    # We want workers to only grab what they are currently processing 
    # rather than hoarding 100 tasks locally and crashing.
    worker_prefetch_multiplier=1,
    
    # Track task start times so we can explicitly see it running
    task_track_started=True,
)

if __name__ == '__main__':
    app.start()
