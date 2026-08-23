from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ScreenJob, Wallet


def enqueue_job(db: Session, address: str, cache_hit: bool = False) -> ScreenJob:
    if db.get(Wallet, address) is None:
        raise KeyError(address)
    existing = db.scalar(
        select(ScreenJob).where(
            ScreenJob.address == address,
            ScreenJob.status.in_(("queued", "running")),
        )
    )
    if existing is not None:
        return existing
    job = ScreenJob(
        id=str(uuid4()),
        address=address,
        status="done" if cache_hit else "queued",
        cache_hit=cache_hit,
        attempts=0,
        updated_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.flush()
    return job


def mark_running(db: Session, job_id: str) -> ScreenJob:
    job = db.get(ScreenJob, job_id)
    if job is None:
        raise KeyError(job_id)
    job.status = "running"
    job.attempts += 1
    job.updated_at = datetime.now(timezone.utc)
    db.flush()
    return job


def mark_done(db: Session, job_id: str, result: dict, cache_hit: bool = False) -> ScreenJob:
    job = db.get(ScreenJob, job_id)
    if job is None:
        raise KeyError(job_id)
    job.status = "done"
    job.result = result
    job.cache_hit = cache_hit
    job.error = None
    job.updated_at = datetime.now(timezone.utc)
    db.flush()
    return job


def mark_failed(db: Session, job_id: str, error: str, dead: bool) -> ScreenJob:
    job = db.get(ScreenJob, job_id)
    if job is None:
        raise KeyError(job_id)
    job.status = "dead" if dead else "failed"
    job.error = error
    job.updated_at = datetime.now(timezone.utc)
    db.flush()
    return job
