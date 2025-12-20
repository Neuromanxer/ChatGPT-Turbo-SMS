# app/workers/celery_app.py
from celery import Celery
import os

celery = Celery(
    "app",
    broker=os.environ["REDIS_URL"],
    backend=os.environ["REDIS_URL"],
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,          # critical
    worker_prefetch_multiplier=1, # prevents overload
)
