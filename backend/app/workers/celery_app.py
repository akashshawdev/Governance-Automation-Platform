"""
Celery Workers
==============
Three core governance automation jobs:
  1. full_asset_scan    — runs all active policies against all active assets
  2. pii_detection_scan — classifies columns for PII across an asset
  3. metadata_quality_job — validates metadata completeness on schedule
"""
from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "governance_workers",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# ── Scheduled jobs (beat) ──────────────────────────────────────────────────
celery_app.conf.beat_schedule = {
    # Job 1: Full governance scan every night at 02:00 UTC
    "nightly-full-asset-scan": {
        "task": "app.workers.tasks.full_asset_scan",
        "schedule": crontab(hour=2, minute=0),
        "kwargs": {"triggered_by": "scheduler"},
    },
    # Job 2: PII detection sweep every 6 hours
    "pii-detection-sweep": {
        "task": "app.workers.tasks.pii_detection_scan",
        "schedule": crontab(minute=0, hour="*/6"),
        "kwargs": {"asset_id": None},  # None = scan all
    },
    # Job 3: Metadata quality check every Monday at 08:00 UTC
    "weekly-metadata-quality-check": {
        "task": "app.workers.tasks.metadata_quality_job",
        "schedule": crontab(day_of_week=1, hour=8, minute=0),
    },
}
