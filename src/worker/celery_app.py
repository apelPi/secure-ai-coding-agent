from celery import Celery

from src.config import settings

celery_app = Celery("tasks", broker=settings.redis_url)
celery_app.conf.imports = ("src.worker.tasks",)