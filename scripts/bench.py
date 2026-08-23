"""Compare sequential scan vs index for 1-hop counterparty lookup."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import text

from app.db import SessionLocal, init_db
from app.seed import planted_addresses, seed_database
from sqlalchemy import func, select
from app.models import Transfer


def _time_query(db, address: str) -> float:
    sql = text(
        """
        EXPLAIN ANALYZE
        SELECT COUNT(*)
        FROM transfers
        WHERE from_address = :address OR to_address = :address
        """
    )
    start = time.perf_counter()
    rows = list(db.execute(sql, {"address": address}))
    elapsed_ms = (time.perf_counter() - start) * 1000
    plan = "\n".join(str(row[0]) for row in rows)
    return elapsed_ms, plan


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(Transfer)) or 0
        if not existing:
            seed_database(db, noise_transfers=50_000)
            db.commit()
        address = planted_addresses()["mixer_counterparty"]

        db.execute(text("DROP INDEX IF EXISTS idx_transfers_from"))
        db.execute(text("DROP INDEX IF EXISTS idx_transfers_to"))
        db.commit()
        db.execute(text("ANALYZE transfers"))
        unindexed_ms, unindexed_plan = _time_query(db, address)

        db.execute(text("CREATE INDEX IF NOT EXISTS idx_transfers_from ON transfers (from_address)"))
        db.execute(text("CREATE INDEX IF NOT EXISTS idx_transfers_to ON transfers (to_address)"))
        db.commit()
        db.execute(text("ANALYZE transfers"))
        indexed_ms, indexed_plan = _time_query(db, address)

        report = {
            "address": address,
            "unindexed_ms": round(unindexed_ms, 3),
            "indexed_ms": round(indexed_ms, 3),
            "speedup": round(unindexed_ms / indexed_ms, 2) if indexed_ms else None,
            "unindexed_plan_has_seq_scan": "Seq Scan" in unindexed_plan,
            "indexed_plan_has_index": "Index" in indexed_plan,
        }
        out = Path("reports/query_bench.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
