CREATE TABLE IF NOT EXISTS query_audit_log (
    id BIGSERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    user_query TEXT NOT NULL,
    generated_sql TEXT,
    validation_ok BOOLEAN NOT NULL,
    validation_reason TEXT,
    result BIGINT,
    error_message TEXT,
    latency_ms INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_query_audit_log_user_id_created_at
    ON query_audit_log(user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_query_audit_log_created_at
    ON query_audit_log(created_at DESC);
