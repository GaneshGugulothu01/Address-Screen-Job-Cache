from fastapi import FastAPI

from app.api import router
from app.db import init_db

app = FastAPI(
    title="Address Screen Job Cache",
    description="Async wallet screening with Redis cache-aside, Celery retries, and SQL 1-hop scoring.",
    version="0.1.0",
)


@app.on_event("startup")
def startup() -> None:
    init_db()


app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "address-screen-job-cache", "docs": "/docs", "health": "/v1/health"}
