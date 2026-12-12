-- Layers:  raw (files as-is, all TEXT)  ->  staging (typed, cleaned)  ->  mart (star schema for BI)
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;
CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE IF NOT EXISTS ops.pipeline_runs (
    run_id          BIGSERIAL PRIMARY KEY,
    step            TEXT NOT NULL,
    status          TEXT NOT NULL,
    rows_processed  BIGINT,
    duration_sec    NUMERIC(10, 2),
    run_at          TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ops.loaded_files (
    table_name  TEXT,
    file_name   TEXT,
    checksum    TEXT,
    row_count   BIGINT,
    loaded_at   TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ops.data_quality_checks (
    check_name   TEXT,
    table_name   TEXT,
    failed_rows  BIGINT,
    passed       BOOLEAN,
    checked_at   TIMESTAMP DEFAULT now()
);
