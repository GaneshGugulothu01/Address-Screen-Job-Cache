"""Deterministic 50k-transfer ledger for cache, queue, and SQL bench."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from random import Random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import SessionLocal, init_db
from app.models import Label, Transfer, Wallet

PLANTED = {
    "sanctioned_direct": "screen-sanctioned",
    "mixer_counterparty": "screen-mixer-user",
    "clean_exchange": "screen-clean",
}


def addr(label: str) -> str:
    return "0x" + hashlib.sha256(label.encode("utf-8")).hexdigest()[:40]


def planted_addresses() -> dict[str, str]:
    return {key: addr(label) for key, label in PLANTED.items()}


def _wallet(db: Session, label: str, first_seen: datetime) -> str:
    address = addr(label)
    if db.get(Wallet, address) is None:
        db.add(Wallet(address=address, first_seen=first_seen, notes=label))
    return address


def seed_database(db: Session, now: datetime | None = None, noise_transfers: int = 50_000) -> dict[str, int]:
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    rng = Random(7)

    sanctioned = _wallet(db, "lab-sanctioned", now - timedelta(days=400))
    mixer = _wallet(db, "lab-mixer", now - timedelta(days=400))
    exchange = _wallet(db, "lab-exchange", now - timedelta(days=800))
    db.flush()
    db.add(Label(address=sanctioned, tag="sanctioned", source="seed"))
    db.add(Label(address=mixer, tag="mixer", source="seed"))
    db.add(Label(address=exchange, tag="exchange", source="seed"))

    hot = _wallet(db, PLANTED["sanctioned_direct"], now - timedelta(days=20))
    mixer_user = _wallet(db, PLANTED["mixer_counterparty"], now - timedelta(days=40))
    clean = _wallet(db, PLANTED["clean_exchange"], now - timedelta(days=200))
    db.flush()

    db.add(
        Transfer(
            tx_hash="0x" + hashlib.sha256(b"plant-sanc").hexdigest(),
            from_address=hot,
            to_address=sanctioned,
            amount=Decimal("3.25"),
            occurred_at=now - timedelta(hours=10),
        )
    )
    db.add(
        Transfer(
            tx_hash="0x" + hashlib.sha256(b"plant-mix").hexdigest(),
            from_address=mixer_user,
            to_address=mixer,
            amount=Decimal("8.0"),
            occurred_at=now - timedelta(days=2),
        )
    )
    for i in range(6):
        db.add(
            Transfer(
                tx_hash="0x" + hashlib.sha256(f"plant-clean-{i}".encode()).hexdigest(),
                from_address=clean if i % 2 == 0 else exchange,
                to_address=exchange if i % 2 == 0 else clean,
                amount=Decimal("0.4"),
                occurred_at=now - timedelta(days=10 - i),
            )
        )

    noise = [_wallet(db, f"noise-{i}", now - timedelta(days=rng.randint(10, 300))) for i in range(800)]
    db.flush()
    for i in range(noise_transfers):
        src = rng.choice(noise)
        dst = rng.choice(noise)
        if src == dst:
            continue
        db.add(
            Transfer(
                tx_hash="0x" + hashlib.sha256(f"noise-{i}".encode()).hexdigest(),
                from_address=src,
                to_address=dst,
                amount=Decimal(str(round(rng.uniform(0.01, 2.5), 4))),
                occurred_at=now - timedelta(minutes=rng.randint(1, 200_000)),
            )
        )
        if i % 2000 == 0:
            db.flush()

    db.flush()
    return {
        "wallets": int(db.scalar(select(func.count()).select_from(Wallet)) or 0),
        "transfers": int(db.scalar(select(func.count()).select_from(Transfer)) or 0),
        "labels": int(db.scalar(select(func.count()).select_from(Label)) or 0),
    }


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(Transfer)) or 0
        if existing:
            print(f"seed skipped — {existing} transfers present")
        else:
            stats = seed_database(db)
            db.commit()
            print("seeded", stats)
        print("planted", planted_addresses())
    finally:
        db.close()


if __name__ == "__main__":
    main()
