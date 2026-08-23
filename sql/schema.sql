-- Address screen job cache — PostgreSQL 16
CREATE TABLE IF NOT EXISTS wallets (
    address    TEXT PRIMARY KEY,
    first_seen TIMESTAMPTZ NOT NULL,
    notes      TEXT
);

CREATE TABLE IF NOT EXISTS labels (
    id      BIGSERIAL PRIMARY KEY,
    address TEXT NOT NULL REFERENCES wallets(address),
    tag     TEXT NOT NULL,
    source  TEXT NOT NULL,
    UNIQUE (address, tag)
);

CREATE TABLE IF NOT EXISTS transfers (
    tx_hash      TEXT PRIMARY KEY,
    from_address TEXT NOT NULL REFERENCES wallets(address),
    to_address   TEXT NOT NULL REFERENCES wallets(address),
    amount       NUMERIC(24, 8) NOT NULL CHECK (amount > 0),
    asset        TEXT NOT NULL DEFAULT 'ETH',
    occurred_at  TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_transfers_from ON transfers(from_address);
CREATE INDEX IF NOT EXISTS idx_transfers_to ON transfers(to_address);
CREATE INDEX IF NOT EXISTS idx_transfers_from_time ON transfers(from_address, occurred_at);
CREATE INDEX IF NOT EXISTS idx_transfers_to_time ON transfers(to_address, occurred_at);

CREATE TABLE IF NOT EXISTS screen_jobs (
    id         TEXT PRIMARY KEY,
    address    TEXT NOT NULL REFERENCES wallets(address),
    status     TEXT NOT NULL DEFAULT 'queued',
    attempts   INTEGER NOT NULL DEFAULT 0,
    result     JSONB,
    error      TEXT,
    cache_hit  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON screen_jobs(status);
