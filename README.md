# Address Screen Job Cache

Wallet screening at Compass-like API latency is a **cache and queue** problem, not only a graph problem. This service scores an address with **SQL 1-hop exposure**, stores the result in **Redis (cache-aside)**, and computes misses on a **Celery worker** with retries and a dead-letter status.

It is a local intern-scale analogue of Merkle Science's screening path — not their product, not a live chain indexer.

## Who it is for

A hiring manager who asked for Redis, queues, Docker, and PostgreSQL query sense — the depth that a single FastAPI+BFS repo cannot show.

## Sample result (computed in this repo)

## Sample result (computed in this repo)

`python scripts\eval.py` wrote `reports/eval.json` on the current local seed (308 transfers left from tests — not 50k):

| Planted wallet | Score | Band | Cache stored |
| --- | --- | --- | --- |
| Pays a sanctioned address (1 hop) | 61 | high | yes |
| Sends to a mixer (1 hop) | 34 | medium | yes |
| Only talks to an exchange | 0 | low | yes |

DuckDB tag volumes on that seed: mixer 8.0 ETH (1 touch), sanctioned 3.25 ETH (1 touch), exchange 2.4 ETH (6 touches).

This seed is too small to advertise a cache speedup. Re-seed with 50k noise (`python -m app.seed` on an empty DB) then `python scripts\bench.py` for `EXPLAIN ANALYZE` with vs without indexes.

## Architecture

```mermaid
flowchart LR
  API[FastAPI] -->|cache hit| Redis[(Redis)]
  API -->|cache miss| Jobs[screen_jobs]
  Jobs --> Celery[Celery worker]
  Celery --> SQL[Postgres 1-hop score]
  SQL --> Redis
  SQL --> DuckDB[DuckDB rollup]
```

## Tech stack

Python, FastAPI, PostgreSQL 16, Redis 7, Celery, SQLAlchemy 2, DuckDB, Docker Compose, pytest, GitHub Actions.

## How to run (Windows PowerShell)

```powershell
cd C:\Users\HP\Desktop\projects\merkle-science\address-screen-job-cache
docker compose up -d --wait
python -m pip install -r requirements.txt
python -m app.seed
python scripts\eval.py
python scripts\bench.py
python -m pytest -q
```

API: [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)

Sync screen (no worker required):

```powershell
Invoke-RestMethod -Method POST -Uri http://127.0.0.1:8001/v1/screens -ContentType application/json -Body '{"address":"<planted>","sync":true}'
```

Async screen (needs the Compose worker):

```powershell
Invoke-RestMethod -Method POST -Uri http://127.0.0.1:8001/v1/screens -ContentType application/json -Body '{"address":"<planted>","sync":false}'
```

## Sample data

Deterministic seed: labeled sanctioned/mixer/exchange wallets, three planted investigation addresses, and 50k noise transfers for the index bench.

## What was hard

- Cache-aside without stampeding the worker (Redis lock + one open job per address)
- Celery retries then `dead` status instead of infinite requeue
- Honest `EXPLAIN ANALYZE` numbers, not invented speedups
- DuckDB rollup from a CSV export so analytics does not pretend to be the OLTP database

## Interview talking points

- Scoring is SQL aggregation, not another BFS clone of project 1.
- Redis TTL is the intern version of Compass "screen then remember".
- ClickHouse is the production OLAP system; DuckDB is the laptop substitute.
- Worker runs in Linux (`--pool=solo`); Windows hosts the API against Compose.

## License

MIT
