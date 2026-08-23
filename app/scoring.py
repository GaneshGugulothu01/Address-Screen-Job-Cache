"""SQL 1-hop exposure scoring — not a BFS rule engine.

Project 1 walks multi-hop paths in memory. This module stays in SQL: direct
labels plus one-hop illicit counterparties and amount-weighted exposure.
That is the intern-scale analogue of an OLAP rollup (ClickHouse/DuckDB later).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

TAG_WEIGHT = {
    "sanctioned": 80,
    "mixer": 45,
    "darknet": 50,
    "scam": 40,
    "exchange": 0,
}

HOP_DECAY = 0.75


def score_address(db: Session, address: str) -> dict[str, Any]:
    own = db.execute(
        text("SELECT tag FROM labels WHERE address = :address"),
        {"address": address},
    ).scalars().all()
    hop_rows = db.execute(
        text(
            """
            SELECT l.tag, COUNT(*) AS n, COALESCE(SUM(t.amount), 0) AS volume
            FROM transfers t
            JOIN labels l
              ON l.address = CASE
                   WHEN t.from_address = :address THEN t.to_address
                   ELSE t.from_address
                 END
            WHERE t.from_address = :address OR t.to_address = :address
            GROUP BY l.tag
            """
        ),
        {"address": address},
    ).mappings().all()

    score = 0
    reasons: list[dict[str, Any]] = []
    for tag in own:
        weight = TAG_WEIGHT.get(tag, 10)
        if weight:
            score += weight
            reasons.append({"kind": "direct_label", "tag": tag, "weight": weight})

    for row in hop_rows:
        tag = row["tag"]
        weight = int(TAG_WEIGHT.get(tag, 10) * HOP_DECAY)
        if weight <= 0:
            continue
        contribution = min(70, weight + min(15, int(row["n"])))
        score += contribution
        reasons.append(
            {
                "kind": "one_hop",
                "tag": tag,
                "counterparties": int(row["n"]),
                "volume": float(row["volume"]),
                "weight": contribution,
            }
        )

    score = min(100, score)
    if score >= 75:
        band = "critical"
    elif score >= 50:
        band = "high"
    elif score >= 25:
        band = "medium"
    else:
        band = "low"

    return {
        "address": address,
        "risk_score": score,
        "risk_band": band,
        "reasons": reasons,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
