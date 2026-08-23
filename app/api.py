from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.cache import cache_stats, get_cached, set_cached
from app.celery_app import celery_app
from app.db import get_db
from app.jobs import enqueue_job, mark_done
from app.models import ScreenJob
from app.scoring import score_address
from app.tasks import screen_address_task

router = APIRouter(prefix="/v1")


class ScreenIn(BaseModel):
    address: str = Field(pattern=r"^0x[a-fA-F0-9]{40}$")
    sync: bool = False


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}


@router.post("/screens")
def create_screen(body: ScreenIn, db: Session = Depends(get_db)) -> dict:
    address = body.address.lower()
    cached = get_cached(address)
    if cached is not None:
        try:
            job = enqueue_job(db, address, cache_hit=True)
        except KeyError:
            raise HTTPException(status_code=404, detail="wallet not found") from None
        mark_done(db, job.id, cached, cache_hit=True)
        return {"job_id": job.id, "status": "done", "cache": "hit", "result": cached}

    try:
        job = enqueue_job(db, address, cache_hit=False)
    except KeyError:
        raise HTTPException(status_code=404, detail="wallet not found") from None

    if body.sync:
        result = score_address(db, address)
        set_cached(address, result)
        mark_done(db, job.id, result, cache_hit=False)
        return {"job_id": job.id, "status": "done", "cache": "miss", "result": result}

    screen_address_task.delay(job.id)
    return {"job_id": job.id, "status": job.status, "cache": "miss"}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_db)) -> dict:
    job = db.get(ScreenJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return {
        "job_id": job.id,
        "address": job.address,
        "status": job.status,
        "attempts": job.attempts,
        "cache_hit": job.cache_hit,
        "result": job.result,
        "error": job.error,
    }


@router.get("/stats")
def stats() -> dict:
    return cache_stats()
