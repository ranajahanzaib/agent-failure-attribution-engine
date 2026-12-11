CREATE TABLE IF NOT EXISTS traces (
    trace_id TEXT PRIMARY KEY,
    event_count BIGINT NOT NULL CHECK (event_count >= 0),
    events JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS traces_created_at_idx ON traces (created_at DESC);

CREATE TABLE IF NOT EXISTS analysis_jobs (
    job_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trace_id TEXT NOT NULL REFERENCES traces(trace_id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK (status IN ('queued', 'running', 'complete', 'failed')) DEFAULT 'queued',
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS analysis_jobs_queue_idx ON analysis_jobs (status, created_at) WHERE status = 'queued';
