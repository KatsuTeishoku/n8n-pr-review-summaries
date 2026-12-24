-- Project 11: n8n AI Pull Request Review Summaries (v1.0.0)
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS pr_review;

CREATE TABLE IF NOT EXISTS pr_review.reviewer_config (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS pr_review.webhook_deliveries (
  delivery_id TEXT PRIMARY KEY,
  provider TEXT NOT NULL CHECK (provider IN ('github', 'gitlab')),
  repo TEXT NOT NULL,
  pr_number INT NOT NULL,
  commit_sha TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'accepted',
  received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS pr_review.pull_requests (
  id BIGSERIAL PRIMARY KEY,
  provider TEXT NOT NULL CHECK (provider IN ('github', 'gitlab')),
  repo TEXT NOT NULL,
  pr_number INT NOT NULL,
  commit_sha TEXT NOT NULL,
  title TEXT NOT NULL DEFAULT '',
  author TEXT NOT NULL DEFAULT 'unknown',
  source_branch TEXT NOT NULL DEFAULT 'feature',
  target_branch TEXT NOT NULL DEFAULT 'main',
  pr_url TEXT NOT NULL DEFAULT '',
  diff_url TEXT NOT NULL DEFAULT '',
  raw_diff TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'reviewed', 'failed')),
  lease_until TIMESTAMPTZ,
  tries INT NOT NULL DEFAULT 0,
  last_error TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (provider, repo, pr_number, commit_sha)
);

CREATE INDEX IF NOT EXISTS idx_pr_status_lease ON pr_review.pull_requests (status, lease_until);
CREATE INDEX IF NOT EXISTS idx_pr_created_at ON pr_review.pull_requests (created_at DESC);

CREATE TABLE IF NOT EXISTS pr_review.reviews (
  id BIGSERIAL PRIMARY KEY,
  pr_id BIGINT NOT NULL REFERENCES pr_review.pull_requests(id) ON DELETE CASCADE,
  provider TEXT NOT NULL CHECK (provider IN ('github', 'gitlab')),
  repo TEXT NOT NULL,
  pr_number INT NOT NULL,
  commit_sha TEXT NOT NULL,
  summary TEXT NOT NULL,
  risk_level TEXT NOT NULL CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
  risk_score INT NOT NULL DEFAULT 0 CHECK (risk_score >= 0 AND risk_score <= 100),
  approval_recommendation TEXT NOT NULL DEFAULT 'comment',
  risk_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
  file_notes JSONB NOT NULL DEFAULT '[]'::jsonb,
  redacted_count INT NOT NULL DEFAULT 0,
  files_changed INT NOT NULL DEFAULT 0,
  lines_added INT NOT NULL DEFAULT 0,
  lines_removed INT NOT NULL DEFAULT 0,
  ai_provider TEXT NOT NULL DEFAULT 'mock',
  ai_model TEXT NOT NULL DEFAULT 'local-pr-reviewer-v1',
  ai_latency_ms NUMERIC(10,2) NOT NULL DEFAULT 0,
  ai_json_valid BOOLEAN NOT NULL DEFAULT true,
  comment_markdown TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (provider, repo, pr_number, commit_sha)
);

CREATE INDEX IF NOT EXISTS idx_reviews_created_at ON pr_review.reviews (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reviews_risk_level ON pr_review.reviews (risk_level);

CREATE TABLE IF NOT EXISTS pr_review.comment_outbox (
  id BIGSERIAL PRIMARY KEY,
  review_id BIGINT NOT NULL REFERENCES pr_review.reviews(id) ON DELETE CASCADE,
  provider TEXT NOT NULL CHECK (provider IN ('github', 'gitlab')),
  repo TEXT NOT NULL,
  pr_number INT NOT NULL,
  commit_sha TEXT NOT NULL,
  action TEXT NOT NULL DEFAULT 'post_comment',
  comment_body TEXT NOT NULL,
  external_comment_id TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'sent', 'failed', 'dead')),
  tries INT NOT NULL DEFAULT 0,
  max_tries INT NOT NULL DEFAULT 40,
  next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  lease_until TIMESTAMPTZ,
  last_http_status INT,
  last_error TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  sent_at TIMESTAMPTZ,
  UNIQUE (provider, repo, pr_number, commit_sha)
);

CREATE INDEX IF NOT EXISTS idx_outbox_pending ON pr_review.comment_outbox (status, next_attempt_at, lease_until);

CREATE TABLE IF NOT EXISTS pr_review.daily_digests (
  id BIGSERIAL PRIMARY KEY,
  digest_date DATE NOT NULL UNIQUE,
  total_prs INT NOT NULL DEFAULT 0,
  critical_high_prs INT NOT NULL DEFAULT 0,
  total_flags INT NOT NULL DEFAULT 0,
  total_redactions INT NOT NULL DEFAULT 0,
  summary_md TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Least-privilege read-only views for Grafana (grafana_ro)
CREATE OR REPLACE VIEW pr_review.v_pull_requests AS
SELECT
  id, provider, repo, pr_number, commit_sha, title, author,
  source_branch, target_branch, pr_url, status, tries, created_at, updated_at
FROM pr_review.pull_requests;

CREATE OR REPLACE VIEW pr_review.v_reviews AS
SELECT
  r.id, r.pr_id, r.provider, r.repo, r.pr_number, r.commit_sha,
  p.title, p.author, p.source_branch, p.target_branch,
  r.summary, r.risk_level, r.risk_score, r.approval_recommendation,
  jsonb_array_length(r.risk_flags) AS flag_count,
  r.redacted_count, r.files_changed, r.lines_added, r.lines_removed,
  r.ai_provider, r.ai_model, r.ai_latency_ms, r.ai_json_valid, r.created_at
FROM pr_review.reviews r
JOIN pr_review.pull_requests p ON p.id = r.pr_id;

CREATE OR REPLACE VIEW pr_review.v_risk_flags AS
SELECT
  r.id AS review_id,
  r.provider,
  r.repo,
  r.pr_number,
  r.risk_level,
  r.created_at,
  COALESCE(f->>'category', 'other') AS category,
  COALESCE(f->>'severity', 'medium') AS severity,
  COALESCE(f->>'file', '') AS file_path,
  COALESCE(f->>'detail', '') AS detail
FROM pr_review.reviews r
CROSS JOIN LATERAL jsonb_array_elements(r.risk_flags) AS f;

CREATE OR REPLACE VIEW pr_review.v_outbox_summary AS
SELECT
  id, review_id, provider, repo, pr_number, commit_sha,
  status, tries, max_tries, last_http_status, external_comment_id,
  created_at, sent_at,
  EXTRACT(EPOCH FROM (COALESCE(sent_at, now()) - created_at))::NUMERIC(10,2) AS delivery_sec
FROM pr_review.comment_outbox;

CREATE OR REPLACE VIEW pr_review.v_kpis AS
SELECT
  (SELECT COUNT(*) FROM pr_review.pull_requests) AS total_prs,
  (SELECT COUNT(*) FROM pr_review.reviews) AS total_reviews,
  (SELECT COUNT(*) FROM pr_review.reviews WHERE risk_level IN ('high', 'critical')) AS high_critical_prs,
  (SELECT COALESCE(SUM(jsonb_array_length(risk_flags)), 0) FROM pr_review.reviews) AS total_risk_flags,
  (SELECT COALESCE(SUM(redacted_count), 0) FROM pr_review.reviews) AS total_redactions,
  (SELECT COUNT(*) FROM pr_review.comment_outbox WHERE status = 'sent') AS comments_sent,
  (SELECT COUNT(*) FROM pr_review.comment_outbox WHERE status IN ('pending', 'processing', 'failed')) AS comments_pending,
  (SELECT COALESCE(ROUND(AVG(ai_latency_ms)::NUMERIC, 1), 0) FROM pr_review.reviews) AS avg_ai_latency_ms,
  (SELECT COALESCE(ROUND(100.0 * COUNT(*) FILTER (WHERE ai_json_valid) / NULLIF(COUNT(*), 0), 1), 100.0) FROM pr_review.reviews) AS json_valid_pct;
