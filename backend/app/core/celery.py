from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery("hrms", broker=settings.redis_url, include=["app.tasks.email", "app.tasks.reminders"])
celery_app.conf.update(
    task_acks_late=True,
    task_ignore_result=True,
    timezone=settings.timezone,
    beat_schedule={
        "announcements": {"task": "app.tasks.reminders.publish_announcements", "schedule": crontab()},
        "task-reminders": {"task": "app.tasks.reminders.task_reminders", "schedule": crontab(hour=9, minute=0)},
        "purge-expired": {"task": "app.tasks.reminders.purge_expired", "schedule": crontab(hour=2, minute=0)},
    },
)
