"""DuckDB rollup over a CSV export of transfers — local stand-in for ClickHouse."""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Label, Transfer

REPORTS = Path("reports")


def export_and_histogram(db: Session) -> dict:
    REPORTS.mkdir(parents=True, exist_ok=True)
    csv_path = REPORTS / "transfers.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["tx_hash", "from_address", "to_address", "amount", "occurred_at"])
        for row in db.scalars(select(Transfer)).yield_per(2000):
            writer.writerow(
                [row.tx_hash, row.from_address, row.to_address, str(row.amount), row.occurred_at.isoformat()]
            )

    labels_path = REPORTS / "labels.csv"
    with labels_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["address", "tag"])
        for row in db.scalars(select(Label)).all():
            writer.writerow([row.address, row.tag])

    con = duckdb.connect(str(REPORTS / "rollup.duckdb"))
    con.execute(
        f"CREATE OR REPLACE TABLE transfers AS SELECT * FROM read_csv_auto('{csv_path.as_posix()}')"
    )
    con.execute(
        f"CREATE OR REPLACE TABLE labels AS SELECT * FROM read_csv_auto('{labels_path.as_posix()}')"
    )
    tagged = con.execute(
        """
        SELECT l.tag, COUNT(*) AS transfer_touches, ROUND(SUM(t.amount), 4) AS volume
        FROM transfers t
        JOIN labels l ON l.address = t.from_address OR l.address = t.to_address
        GROUP BY l.tag
        ORDER BY volume DESC
        """
    ).fetchall()
    con.close()
    return {
        "by_tag": [
            {"tag": tag, "transfer_touches": int(n), "volume": float(vol)}
            for tag, n, vol in tagged
        ]
    }
