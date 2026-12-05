-- Review-only bootstrap for an isolated PostgreSQL database. Never rerun/reset a live ledger.
BEGIN;
CREATE ROLE ae_replay_writer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
CREATE SCHEMA ae_replay_private;
REVOKE ALL ON SCHEMA ae_replay_private FROM PUBLIC;
CREATE TABLE ae_replay_private.claims (
 replay_key text PRIMARY KEY CHECK (replay_key ~ '^[a-f0-9]{64}$'),
 expires_at timestamptz NOT NULL CHECK (isfinite(expires_at)),
 claimed_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
REVOKE ALL ON TABLE ae_replay_private.claims FROM PUBLIC;
ALTER TABLE ae_replay_private.claims ENABLE ROW LEVEL SECURITY;
CREATE POLICY replay_insert ON ae_replay_private.claims FOR INSERT TO ae_replay_writer WITH CHECK (true);
CREATE POLICY replay_select ON ae_replay_private.claims FOR SELECT TO ae_replay_writer USING (true);
GRANT USAGE ON SCHEMA ae_replay_private TO ae_replay_writer;
GRANT INSERT(replay_key,expires_at), SELECT(replay_key) ON ae_replay_private.claims TO ae_replay_writer;
-- No UPDATE, DELETE, TRUNCATE or schema CREATE granted to the writer.
CREATE FUNCTION ae_replay_private.reserve(p_key text,p_expiry timestamptz)
RETURNS boolean LANGUAGE sql SECURITY INVOKER SET search_path = pg_catalog AS $$
 WITH inserted AS (
 INSERT INTO ae_replay_private.claims(replay_key,expires_at)
 VALUES (p_key,p_expiry) ON CONFLICT(replay_key) DO NOTHING RETURNING replay_key
 ) SELECT EXISTS(SELECT 1 FROM inserted);
$$;
REVOKE ALL ON FUNCTION ae_replay_private.reserve(text,timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION ae_replay_private.reserve(text,timestamptz) TO ae_replay_writer;
-- Review-only deterministic manifest over every retained claim; owner/invoker only.
CREATE FUNCTION ae_replay_private.review_manifest_v1()
RETURNS TABLE(claim_count bigint, digest_hex text)
LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path = pg_catalog AS $ledger_manifest$
DECLARE
  item record;
  chain bytea := sha256(convert_to('agent-economy.replay-ledger.manifest.v1', 'UTF8'));
  n bigint := 0;
BEGIN
  FOR item IN SELECT replay_key, expires_at, claimed_at FROM ae_replay_private.claims
    ORDER BY replay_key COLLATE "C"
  LOOP
    n := n + 1;
    IF n > 100000 OR NOT isfinite(item.expires_at) OR NOT isfinite(item.claimed_at) THEN
      RAISE EXCEPTION 'replay_manifest_limit_or_invalid_time';
    END IF;
    chain := sha256(chain || convert_to(item.replay_key || '|' ||
      trunc(extract(epoch FROM item.expires_at) * 1000000)::text || '|' ||
      trunc(extract(epoch FROM item.claimed_at) * 1000000)::text || chr(10), 'UTF8'));
  END LOOP;
  RETURN QUERY SELECT n, encode(chain, 'hex');
END;
$ledger_manifest$;
REVOKE ALL ON FUNCTION ae_replay_private.review_manifest_v1() FROM PUBLIC;
COMMIT;
