"""Score planted wallets and emit cache-miss then cache-hit timings."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import func, select

from app.analytics import export_and_histogram
from app.cache import get_cached, set_cached
from app.db import SessionLocal, init_db
from app.models import Transfer
from app.scoring import score_address
from app.seed import planted_addresses, seed_database


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(Transfer)) or 0
        if not existing:
            seed_database(db, noise_transfers=2_000)
            db.commit()
        planted = planted_addresses()
        cases = {}
        for name, address in planted.items():
            miss_start = time.perf_counter()
            result = score_address(db, address)
            miss_ms = (time.perf_counter() - miss_start) * 1000
            set_cached(address, result)
            hit_start = time.perf_counter()
            cached = get_cached(address)
            hit_ms = (time.perf_counter() - hit_start) * 1000
            cases[name] = {
                "address": address,
                "risk_score": result["risk_score"],
                "risk_band": result["risk_band"],
                "reason_kinds": [item["kind"] for item in result["reasons"]],
                "compute_ms": round(miss_ms, 3),
                "cache_hit_ms": round(hit_ms, 3),
                "cached_ok": cached is not None,
            }
        histogram = export_and_histogram(db)
        report = {"cases": cases, "duckdb": histogram}
        out = Path("reports/eval.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
