-- ═══════════════════════════════════════════════════════════════════════
--  SmartGrid Sentinel — Supabase Migration Script
--  Run this ONCE in the Supabase SQL Editor before starting the server.
--  Dashboard → SQL Editor → New Query → paste → Run
-- ═══════════════════════════════════════════════════════════════════════

-- ── consumers ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS consumers (
    consumer_code       TEXT PRIMARY KEY,
    name                TEXT NOT NULL DEFAULT '',
    zone                TEXT NOT NULL DEFAULT '',
    latitude            DOUBLE PRECISION NOT NULL DEFAULT 0,
    longitude           DOUBLE PRECISION NOT NULL DEFAULT 0,
    transformer_id      TEXT NOT NULL DEFAULT '',
    contracted_load_kw  DOUBLE PRECISION NOT NULL DEFAULT 5.0
);

-- ── meter_readings ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS meter_readings (
    id              BIGSERIAL PRIMARY KEY,
    consumer_code   TEXT NOT NULL REFERENCES consumers(consumer_code),
    timestamp       TIMESTAMPTZ NOT NULL,
    voltage         DOUBLE PRECISION NOT NULL DEFAULT 0,
    current         DOUBLE PRECISION NOT NULL DEFAULT 0,
    power_factor    DOUBLE PRECISION NOT NULL DEFAULT 0,
    kwh             DOUBLE PRECISION NOT NULL DEFAULT 0,
    temperature     DOUBLE PRECISION NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_meter_readings_consumer_ts
    ON meter_readings (consumer_code, timestamp);

-- ── transformer_loads ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS transformer_loads (
    id              BIGSERIAL PRIMARY KEY,
    transformer_id  TEXT NOT NULL,
    timestamp       TIMESTAMPTZ NOT NULL,
    input_kwh       DOUBLE PRECISION NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_transformer_loads_transformer_ts
    ON transformer_loads (transformer_id, timestamp);

-- ── risk_scores ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS risk_scores (
    id                  BIGSERIAL PRIMARY KEY,
    consumer_code       TEXT NOT NULL REFERENCES consumers(consumer_code),
    timestamp           TIMESTAMPTZ NOT NULL,
    rf_score            DOUBLE PRECISION NOT NULL DEFAULT 0,
    xgb_score           DOUBLE PRECISION NOT NULL DEFAULT 0,
    autoencoder_score   DOUBLE PRECISION NOT NULL DEFAULT 0,
    ensemble_score      DOUBLE PRECISION NOT NULL DEFAULT 0,
    risk_band           TEXT NOT NULL DEFAULT 'Normal',
    explanation         TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_risk_scores_consumer_ts
    ON risk_scores (consumer_code, timestamp DESC);

-- ── evidence_records ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS evidence_records (
    case_id             TEXT PRIMARY KEY,
    consumer_code       TEXT NOT NULL REFERENCES consumers(consumer_code),
    timestamp           TIMESTAMPTZ NOT NULL,
    risk_score          DOUBLE PRECISION NOT NULL DEFAULT 0,
    detection_type      TEXT NOT NULL DEFAULT '',
    ai_model_version    TEXT NOT NULL DEFAULT '',
    evidence_hash       TEXT NOT NULL DEFAULT '',
    block_index         INTEGER NOT NULL DEFAULT 0,
    status              TEXT NOT NULL DEFAULT 'OPEN'
);

CREATE INDEX IF NOT EXISTS idx_evidence_records_status
    ON evidence_records (status);

-- ── satellite_observations ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS satellite_observations (
    id              BIGSERIAL PRIMARY KEY,
    consumer_code   TEXT NOT NULL REFERENCES consumers(consumer_code),
    timestamp       TIMESTAMPTZ NOT NULL,
    satellite_date  TEXT NOT NULL DEFAULT '',
    radiance        DOUBLE PRECISION NOT NULL DEFAULT 0,
    cloud_cover_pct DOUBLE PRECISION NOT NULL DEFAULT 0,
    expected_kwh    DOUBLE PRECISION NOT NULL DEFAULT 0,
    actual_kwh      DOUBLE PRECISION NOT NULL DEFAULT 0,
    mismatch_pct    DOUBLE PRECISION NOT NULL DEFAULT 0,
    satellite_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    mismatch_status TEXT NOT NULL DEFAULT 'Normal',
    data_source     TEXT NOT NULL DEFAULT 'SIMULATED',
    fused_score     DOUBLE PRECISION
);

CREATE INDEX IF NOT EXISTS idx_satellite_obs_consumer_ts
    ON satellite_observations (consumer_code, timestamp DESC);

-- ── supply_nodes ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS supply_nodes (
    node_code       TEXT PRIMARY KEY,
    name            TEXT NOT NULL DEFAULT '',
    zone            TEXT NOT NULL DEFAULT '',
    latitude        DOUBLE PRECISION NOT NULL DEFAULT 0,
    longitude       DOUBLE PRECISION NOT NULL DEFAULT 0,
    capacity_kw     DOUBLE PRECISION NOT NULL DEFAULT 500.0
);

-- ── transmission_tracts ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS transmission_tracts (
    tract_code          TEXT PRIMARY KEY,
    supply_node_code    TEXT NOT NULL REFERENCES supply_nodes(node_code),
    consumer_code       TEXT NOT NULL REFERENCES consumers(consumer_code),
    length_km           DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    expected_loss_pct   DOUBLE PRECISION NOT NULL DEFAULT 0.05,
    active              INTEGER NOT NULL DEFAULT 1,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transmission_tracts_node
    ON transmission_tracts (supply_node_code);

-- ── tract_readings ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tract_readings (
    id                  BIGSERIAL PRIMARY KEY,
    tract_code          TEXT NOT NULL REFERENCES transmission_tracts(tract_code),
    timestamp           TIMESTAMPTZ NOT NULL,
    supply_kwh          DOUBLE PRECISION NOT NULL DEFAULT 0,
    received_kwh        DOUBLE PRECISION NOT NULL DEFAULT 0,
    technical_loss_kwh  DOUBLE PRECISION NOT NULL DEFAULT 0,
    theft_kwh           DOUBLE PRECISION NOT NULL DEFAULT 0,
    theft_pct           DOUBLE PRECISION NOT NULL DEFAULT 0,
    status              TEXT NOT NULL DEFAULT 'Normal'
);

CREATE INDEX IF NOT EXISTS idx_tract_readings_tract_ts
    ON tract_readings (tract_code, timestamp DESC);

-- ── chain_blocks ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS chain_blocks (
    index           INTEGER PRIMARY KEY,
    timestamp       TEXT NOT NULL,
    data            TEXT NOT NULL,   -- JSON-encoded payload
    previous_hash   TEXT NOT NULL,
    hash            TEXT NOT NULL
);
