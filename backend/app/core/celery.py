from celery import Celery

from app.core.config import settings

celery_app = Celery("hrms", broker=settings.redis_url, include=["app.tasks.email"])
celery_app.conf.update(task_acks_late=True, task_ignore_result=True)
