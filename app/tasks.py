from celery import Celery
import os

from app import create_app, db
from app.models import URL

# Create Flask app
flask_app = create_app()

# Create Celery app
celery = Celery(
    __name__,
    broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    backend=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


@celery.task(bind=True, max_retries=3)
def record_click(self, short_code, ip):
    """
    Background task to increment click count.
    """
    try:
        with flask_app.app_context():

            url_record = URL.query.filter_by(short_code=short_code).first()

            if url_record:
                url_record.click_count += 1
                db.session.commit()

    except Exception as exc:
        db.session.rollback()
        raise self.retry(exc=exc, countdown=5)
