from celery.utils.log import get_task_logger

from app.cache import acquire_lock, release_lock, set_cached
from app.celery_app import celery_app
from app.db import SessionLocal
from app.jobs import mark_done, mark_failed, mark_running
from app.scoring import score_address

log = get_task_logger(__name__)
MAX_ATTEMPTS = 3


@celery_app.task(bind=True, max_retries=MAX_ATTEMPTS - 1, acks_late=True)
def screen_address_task(self, job_id: str) -> dict:
    db = SessionLocal()
    job = None
    try:
        job = mark_running(db, job_id)
        if not acquire_lock(job.address):
            raise RuntimeError("could not acquire screen lock")
        try:
            result = score_address(db, job.address)
            set_cached(job.address, result)
            mark_done(db, job_id, result, cache_hit=False)
            db.commit()
            return result
        finally:
            release_lock(job.address)
    except Exception as exc:  # noqa: BLE001 — worker must record any failure
        db.rollback()
        attempts = (job.attempts if job is not None else self.request.retries) + 1
        dead = attempts >= MAX_ATTEMPTS
        try:
            db2 = SessionLocal()
            try:
                mark_failed(db2, job_id, str(exc), dead=dead)
                db2.commit()
            finally:
                db2.close()
        except Exception:
            log.exception("failed to persist job error for %s", job_id)
        if not dead:
            raise self.retry(exc=exc, countdown=2 ** self.request.retries)
        return {"error": str(exc), "status": "dead"}
    finally:
        db.close()
