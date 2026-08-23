import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://merkle:merkle@localhost:5434/screencache"
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6380/0")

import pytest
from sqlalchemy.orm import Session

from app.cache import redis_client
from app.db import SessionLocal, engine, init_db
from app.models import Base
from app.seed import seed_database


@pytest.fixture(scope="session")
def _schema() -> None:
    Base.metadata.drop_all(bind=engine)
    init_db()


@pytest.fixture
def seeded_db(_schema: None):
    redis_client.flushdb()
    session: Session = SessionLocal()
    try:
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
        seed_database(session, noise_transfers=300)
        session.commit()
        yield session
    finally:
        session.close()
