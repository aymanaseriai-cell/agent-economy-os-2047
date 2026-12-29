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
COMMIT;
