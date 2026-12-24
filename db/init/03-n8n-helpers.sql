-- Atomic pgcrypto webhook verification, idempotency, and FOR UPDATE SKIP LOCKED outbox helpers

CREATE OR REPLACE FUNCTION pr_review.cfg(p_key TEXT, p_default TEXT DEFAULT '')
RETURNS TEXT LANGUAGE sql STABLE AS $$
  SELECT COALESCE((SELECT value FROM pr_review.reviewer_config WHERE key = p_key), p_default);
$$;

CREATE OR REPLACE FUNCTION pr_review.ingest_webhook_b64(p_b64 TEXT)
RETURNS JSONB LANGUAGE plpgsql AS $$
DECLARE
  v_t0 TIMESTAMPTZ := clock_timestamp();
  v_doc JSONB := convert_from(decode(p_b64, 'base64'), 'UTF8')::jsonb;
  v_provider TEXT := COALESCE(v_doc->>'provider', '');
  v_raw_b64 TEXT := COALESCE(v_doc->>'raw_b64', '');
  v_sig TEXT := COALESCE(v_doc->>'signature_header', '');
  v_delivery TEXT := COALESCE(v_doc->>'delivery_id', '');
  v_repo TEXT := COALESCE(v_doc->>'repo', 'unknown/repo');
  v_pr_num INT := COALESCE((v_doc->>'pr_number')::INT, 0);
  v_sha TEXT := COALESCE(v_doc->>'commit_sha', '');
  v_secret TEXT;
  v_expected TEXT;
  v_del_inserted INT;
  v_pr_id BIGINT;
BEGIN
  IF v_provider = 'github' THEN
    v_secret := pr_review.cfg('github_webhook_secret', '');
    IF v_secret = '' OR v_sig = '' THEN
      RETURN jsonb_build_object('ok', false, 'http_status', 401, 'reason', 'missing_signature');
    END IF;
    v_expected := 'sha256=' || encode(hmac(decode(v_raw_b64, 'base64'), convert_to(v_secret, 'UTF8'), 'sha256'), 'hex');
    IF digest(v_sig, 'sha256') <> digest(v_expected, 'sha256') THEN
      RETURN jsonb_build_object('ok', false, 'http_status', 401, 'reason', 'invalid_signature');
    END IF;
  ELSIF v_provider = 'gitlab' THEN
    v_secret := pr_review.cfg('gitlab_webhook_token', '');
    IF v_secret = '' OR v_sig = '' THEN
      RETURN jsonb_build_object('ok', false, 'http_status', 401, 'reason', 'missing_token');
    END IF;
    IF digest(v_sig, 'sha256') <> digest(v_secret, 'sha256') THEN
      RETURN jsonb_build_object('ok', false, 'http_status', 401, 'reason', 'invalid_token');
    END IF;
  ELSE
    RETURN jsonb_build_object('ok', false, 'http_status', 400, 'reason', 'unsupported_provider');
  END IF;

  IF v_delivery = '' THEN
    v_delivery := v_provider || '-' || v_repo || '-' || v_pr_num || '-' || v_sha;
  END IF;

  INSERT INTO pr_review.webhook_deliveries (delivery_id, provider, repo, pr_number, commit_sha, status)
  VALUES (v_delivery, v_provider, v_repo, v_pr_num, v_sha, 'accepted')
  ON CONFLICT (delivery_id) DO NOTHING;
  GET DIAGNOSTICS v_del_inserted = ROW_COUNT;

  IF v_del_inserted = 0 THEN
    RETURN jsonb_build_object(
      'ok', true,
      'http_status', 200,
      'duplicate', true,
      'queued', false,
      'delivery_id', v_delivery,
      'db_ms', ROUND((EXTRACT(EPOCH FROM (clock_timestamp() - v_t0)) * 1000)::NUMERIC, 3)
    );
  END IF;

  INSERT INTO pr_review.pull_requests (
    provider, repo, pr_number, commit_sha, title, author,
    source_branch, target_branch, pr_url, diff_url, raw_diff, status
  )
  VALUES (
    v_provider,
    v_repo,
    v_pr_num,
    v_sha,
    COALESCE(v_doc->>'title', ''),
    COALESCE(v_doc->>'author', 'unknown'),
    COALESCE(v_doc->>'source_branch', 'feature'),
    COALESCE(v_doc->>'target_branch', 'main'),
    COALESCE(v_doc->>'pr_url', ''),
    COALESCE(v_doc->>'diff_url', ''),
    COALESCE(v_doc->>'inline_diff', ''),
    'pending'
  )
  ON CONFLICT (provider, repo, pr_number, commit_sha) DO NOTHING
  RETURNING id INTO v_pr_id;

  IF v_pr_id IS NULL THEN
    RETURN jsonb_build_object(
      'ok', true,
      'http_status', 200,
      'duplicate', false,
      'commit_duplicate', true,
      'queued', false,
      'delivery_id', v_delivery,
      'db_ms', ROUND((EXTRACT(EPOCH FROM (clock_timestamp() - v_t0)) * 1000)::NUMERIC, 3)
    );
  END IF;

  RETURN jsonb_build_object(
    'ok', true,
    'http_status', 200,
    'duplicate', false,
    'commit_duplicate', false,
    'queued', true,
    'pr_id', v_pr_id,
    'delivery_id', v_delivery,
    'db_ms', ROUND((EXTRACT(EPOCH FROM (clock_timestamp() - v_t0)) * 1000)::NUMERIC, 3)
  );
END;
$$;

CREATE OR REPLACE FUNCTION pr_review.claim_pending_prs(p_limit INT DEFAULT 10)
RETURNS TABLE (
  pr_id BIGINT,
  provider TEXT,
  repo TEXT,
  pr_number INT,
  commit_sha TEXT,
  title TEXT,
  author TEXT,
  source_branch TEXT,
  target_branch TEXT,
  pr_url TEXT,
  diff_url TEXT,
  raw_diff TEXT,
  mode TEXT,
  mock_hub_url TEXT,
  ai_provider TEXT,
  ai_endpoint_url TEXT,
  ai_model TEXT,
  ai_api_key TEXT,
  github_token TEXT,
  gitlab_token TEXT,
  gitlab_base_url TEXT,
  max_diff_chars INT
) LANGUAGE plpgsql AS $$
BEGIN
  -- Reclaim any stale leases
  UPDATE pr_review.pull_requests
  SET status = 'pending', lease_until = NULL, updated_at = now()
  WHERE status = 'processing' AND lease_until IS NOT NULL AND lease_until < now();

  RETURN QUERY
  WITH picked AS (
    SELECT p.id
    FROM pr_review.pull_requests p
    WHERE p.status = 'pending'
    ORDER BY p.id
    LIMIT p_limit
    FOR UPDATE SKIP LOCKED
  ),
  upd AS (
    UPDATE pr_review.pull_requests p
    SET status = 'processing',
        lease_until = now() + interval '60 seconds',
        tries = p.tries + 1,
        updated_at = now()
    FROM picked
    WHERE p.id = picked.id
    RETURNING p.*
  )
  SELECT
    u.id, u.provider, u.repo, u.pr_number, u.commit_sha, u.title, u.author,
    u.source_branch, u.target_branch, u.pr_url, u.diff_url, u.raw_diff,
    pr_review.cfg('mode', 'mock'),
    pr_review.cfg('mock_hub_url', 'http://pr-review-mock-hub:8101'),
    pr_review.cfg('ai_provider', 'mock'),
    pr_review.cfg('ai_endpoint_url', 'http://pr-review-mock-hub:8101/v1/chat/completions'),
    pr_review.cfg('ai_model', 'local-pr-reviewer-v1'),
    pr_review.cfg('ai_api_key', ''),
    pr_review.cfg('github_token', ''),
    pr_review.cfg('gitlab_token', ''),
    pr_review.cfg('gitlab_base_url', 'https://gitlab.com'),
    COALESCE(NULLIF(pr_review.cfg('max_diff_chars', '24000'), '')::INT, 24000)
  FROM upd u;
END;
$$;

CREATE OR REPLACE FUNCTION pr_review.save_review_b64(p_b64 TEXT)
RETURNS JSONB LANGUAGE plpgsql AS $$
DECLARE
  v_doc JSONB := convert_from(decode(p_b64, 'base64'), 'UTF8')::jsonb;
  v_pr_id BIGINT := (v_doc->>'pr_id')::BIGINT;
  v_review_id BIGINT;
  v_outbox_id BIGINT;
  v_max_tries INT := COALESCE(NULLIF(pr_review.cfg('outbox_max_tries', '40'), '')::INT, 40);
BEGIN
  INSERT INTO pr_review.reviews (
    pr_id, provider, repo, pr_number, commit_sha,
    summary, risk_level, risk_score, approval_recommendation,
    risk_flags, file_notes, redacted_count,
    files_changed, lines_added, lines_removed,
    ai_provider, ai_model, ai_latency_ms, ai_json_valid, comment_markdown
  )
  VALUES (
    v_pr_id,
    v_doc->>'provider',
    v_doc->>'repo',
    (v_doc->>'pr_number')::INT,
    v_doc->>'commit_sha',
    COALESCE(v_doc->>'summary', ''),
    COALESCE(v_doc->>'risk_level', 'low'),
    COALESCE((v_doc->>'risk_score')::INT, 0),
    COALESCE(v_doc->>'approval_recommendation', 'comment'),
    COALESCE(v_doc->'risk_flags', '[]'::jsonb),
    COALESCE(v_doc->'file_notes', '[]'::jsonb),
    COALESCE((v_doc->>'redacted_count')::INT, 0),
    COALESCE((v_doc->>'files_changed')::INT, 0),
    COALESCE((v_doc->>'lines_added')::INT, 0),
    COALESCE((v_doc->>'lines_removed')::INT, 0),
    COALESCE(v_doc->>'ai_provider', 'mock'),
    COALESCE(v_doc->>'ai_model', 'local-pr-reviewer-v1'),
    COALESCE((v_doc->>'ai_latency_ms')::NUMERIC, 0),
    COALESCE((v_doc->>'ai_json_valid')::BOOLEAN, true),
    COALESCE(v_doc->>'comment_markdown', '')
  )
  ON CONFLICT (provider, repo, pr_number, commit_sha) DO UPDATE
    SET summary = EXCLUDED.summary,
        risk_level = EXCLUDED.risk_level,
        risk_score = EXCLUDED.risk_score,
        risk_flags = EXCLUDED.risk_flags,
        file_notes = EXCLUDED.file_notes,
        redacted_count = EXCLUDED.redacted_count,
        ai_latency_ms = EXCLUDED.ai_latency_ms,
        ai_json_valid = EXCLUDED.ai_json_valid,
        comment_markdown = EXCLUDED.comment_markdown
  RETURNING id INTO v_review_id;

  UPDATE pr_review.pull_requests
  SET status = 'reviewed', lease_until = NULL, updated_at = now()
  WHERE id = v_pr_id;

  INSERT INTO pr_review.comment_outbox (
    review_id, provider, repo, pr_number, commit_sha,
    action, comment_body, status, max_tries
  )
  VALUES (
    v_review_id,
    v_doc->>'provider',
    v_doc->>'repo',
    (v_doc->>'pr_number')::INT,
    v_doc->>'commit_sha',
    'post_comment',
    COALESCE(v_doc->>'comment_markdown', ''),
    'pending',
    v_max_tries
  )
  ON CONFLICT (provider, repo, pr_number, commit_sha) DO NOTHING
  RETURNING id INTO v_outbox_id;

  RETURN jsonb_build_object(
    'ok', true,
    'review_id', v_review_id,
    'outbox_id', v_outbox_id
  );
END;
$$;

CREATE OR REPLACE FUNCTION pr_review.claim_outbox(p_limit INT DEFAULT 25)
RETURNS TABLE (
  outbox_id BIGINT,
  review_id BIGINT,
  provider TEXT,
  repo TEXT,
  pr_number INT,
  commit_sha TEXT,
  action TEXT,
  comment_body TEXT,
  mode TEXT,
  target_url TEXT,
  auth_header TEXT
) LANGUAGE plpgsql AS $$
DECLARE
  v_mode TEXT := pr_review.cfg('mode', 'mock');
  v_mock TEXT := pr_review.cfg('mock_hub_url', 'http://pr-review-mock-hub:8101');
  v_gh_tok TEXT := pr_review.cfg('github_token', '');
  v_gl_tok TEXT := pr_review.cfg('gitlab_token', '');
  v_gl_base TEXT := pr_review.cfg('gitlab_base_url', 'https://gitlab.com');
BEGIN
  -- Reclaim stale processing leases
  UPDATE pr_review.comment_outbox
  SET status = 'failed', lease_until = NULL, next_attempt_at = now()
  WHERE status = 'processing' AND lease_until IS NOT NULL AND lease_until < now();

  RETURN QUERY
  WITH picked AS (
    SELECT o.id
    FROM pr_review.comment_outbox o
    WHERE o.status IN ('pending', 'failed')
      AND o.next_attempt_at <= now()
      AND o.tries < o.max_tries
    ORDER BY o.id
    LIMIT p_limit
    FOR UPDATE SKIP LOCKED
  ),
  upd AS (
    UPDATE pr_review.comment_outbox o
    SET status = 'processing',
        lease_until = now() + interval '60 seconds',
        tries = o.tries + 1
    FROM picked
    WHERE o.id = picked.id
    RETURNING o.*
  )
  SELECT
    u.id,
    u.review_id,
    u.provider,
    u.repo,
    u.pr_number,
    u.commit_sha,
    u.action,
    u.comment_body,
    v_mode,
    CASE
      WHEN v_mode = 'real' AND u.provider = 'github' THEN
        'https://api.github.com/repos/' || u.repo || '/issues/' || u.pr_number || '/comments'
      WHEN v_mode = 'real' AND u.provider = 'gitlab' THEN
        v_gl_base || '/api/v4/projects/' || replace(u.repo, '/', '%2F') || '/merge_requests/' || u.pr_number || '/notes'
      WHEN u.provider = 'github' THEN
        v_mock || '/api/github/repos/' || u.repo || '/issues/' || u.pr_number || '/comments'
      ELSE
        v_mock || '/api/gitlab/projects/' || replace(u.repo, '/', '%2F') || '/merge_requests/' || u.pr_number || '/notes'
    END,
    CASE
      WHEN v_mode = 'real' AND u.provider = 'github' THEN 'Bearer ' || v_gh_tok
      WHEN v_mode = 'real' AND u.provider = 'gitlab' THEN v_gl_tok
      ELSE ''
    END
  FROM upd u;
END;
$$;

CREATE OR REPLACE FUNCTION pr_review.complete_outbox_b64(p_b64 TEXT)
RETURNS JSONB LANGUAGE plpgsql AS $$
DECLARE
  v_arr JSONB := convert_from(decode(p_b64, 'base64'), 'UTF8')::jsonb;
  v_item JSONB;
  v_sent INT := 0;
  v_failed INT := 0;
  v_id BIGINT;
  v_ok BOOLEAN;
  v_http INT;
  v_ext TEXT;
  v_err TEXT;
BEGIN
  FOR v_item IN SELECT * FROM jsonb_array_elements(v_arr) LOOP
    v_id := (v_item->>'outbox_id')::BIGINT;
    v_ok := COALESCE((v_item->>'ok')::BOOLEAN, false);
    v_http := COALESCE((v_item->>'http_status')::INT, 0);
    v_ext := COALESCE(v_item->>'external_comment_id', '');
    v_err := COALESCE(v_item->>'error', '');

    IF v_ok THEN
      UPDATE pr_review.comment_outbox
      SET status = 'sent',
          sent_at = now(),
          lease_until = NULL,
          last_http_status = v_http,
          external_comment_id = v_ext,
          last_error = ''
      WHERE id = v_id;
      v_sent := v_sent + 1;
    ELSE
      UPDATE pr_review.comment_outbox
      SET status = CASE WHEN tries >= max_tries THEN 'dead' ELSE 'failed' END,
          lease_until = NULL,
          last_http_status = v_http,
          last_error = left(v_err, 500),
          next_attempt_at = now() + make_interval(secs => LEAST(20, GREATEST(2, tries * 2)))
      WHERE id = v_id;
      v_failed := v_failed + 1;
    END IF;
  END LOOP;

  RETURN jsonb_build_object('ok', true, 'sent', v_sent, 'failed', v_failed);
END;
$$;

CREATE OR REPLACE FUNCTION pr_review.compute_daily_digest()
RETURNS JSONB LANGUAGE plpgsql AS $$
DECLARE
  v_total INT;
  v_high INT;
  v_flags INT;
  v_redactions INT;
  v_md TEXT;
BEGIN
  SELECT
    COUNT(*),
    COUNT(*) FILTER (WHERE risk_level IN ('high', 'critical')),
    COALESCE(SUM(jsonb_array_length(risk_flags)), 0),
    COALESCE(SUM(redacted_count), 0)
  INTO v_total, v_high, v_flags, v_redactions
  FROM pr_review.reviews
  WHERE created_at >= now() - interval '24 hours';

  v_md := format(
    'Daily PR Risk Digest (%s): %s PRs reviewed | %s High/Critical | %s risk flags | %s secrets/PII redacted.',
    CURRENT_DATE, v_total, v_high, v_flags, v_redactions
  );

  INSERT INTO pr_review.daily_digests (digest_date, total_prs, critical_high_prs, total_flags, total_redactions, summary_md)
  VALUES (CURRENT_DATE, v_total, v_high, v_flags, v_redactions, v_md)
  ON CONFLICT (digest_date) DO UPDATE
    SET total_prs = EXCLUDED.total_prs,
        critical_high_prs = EXCLUDED.critical_high_prs,
        total_flags = EXCLUDED.total_flags,
        total_redactions = EXCLUDED.total_redactions,
        summary_md = EXCLUDED.summary_md,
        created_at = now();

  RETURN jsonb_build_object(
    'digest_date', CURRENT_DATE,
    'total_prs', v_total,
    'critical_high_prs', v_high,
    'total_flags', v_flags,
    'total_redactions', v_redactions,
    'summary_md', v_md
  );
END;
$$;
