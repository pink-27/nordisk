"""
Celery application configuration for background task processing
"""
import os
from celery import Celery
from app.core.config import get_settings

settings = get_settings()

# Create Celery instance
celery_app = Celery(
    "audit_chatbot",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.document_tasks",
        "app.tasks.embedding_tasks",
        "app.tasks.processing_tasks"
    ]
)

# Celery configuration
celery_app.conf.update(
    # Task routing
    task_routes={
        "app.tasks.document_tasks.*": {"queue": "document_processing"},
        "app.tasks.embedding_tasks.*": {"queue": "embedding_generation"},
        "app.tasks.processing_tasks.*": {"queue": "general_processing"},
    },
    
    # Task execution settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    
    # Task result settings
    result_expires=3600,  # Results expire after 1 hour
    task_track_started=True,
    task_send_sent_event=True,
    
    # Worker settings
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_max_tasks_per_child=1000,
    
    # Retry settings
    task_default_retry_delay=60,  # 1 minute
    task_max_retries=3,
    
    # Task time limits
    task_soft_time_limit=300,  # 5 minutes soft limit
    task_time_limit=600,       # 10 minutes hard limit
    
    # Beat schedule for periodic tasks (if needed)
    beat_schedule={
        "cleanup-failed-tasks": {
            "task": "app.tasks.processing_tasks.cleanup_failed_tasks",
            "schedule": 3600.0,  # Run every hour
        },
    },
)

# Task annotations for specific task configurations
celery_app.conf.task_annotations = {
    "app.tasks.embedding_tasks.generate_document_embeddings": {
        "rate_limit": "10/m",  # Limit embedding generation to 10 per minute
        "time_limit": 300,     # 5 minute limit for embedding generation
    },
    "app.tasks.document_tasks.process_document_text": {
        "rate_limit": "20/m",  # Limit document processing to 20 per minute
        "time_limit": 180,     # 3 minute limit for document processing
    },
}