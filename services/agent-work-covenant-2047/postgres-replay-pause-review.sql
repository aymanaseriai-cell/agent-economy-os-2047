-- REVIEW ONLY: run as the authorized ledger administrator, never the writer.
-- Disable new reservations without deleting or modifying retained proof keys.
-- Quiesce application traffic and drain in-flight transactions before applying.
BEGIN;
REVOKE EXECUTE ON FUNCTION ae_replay_private.reserve(text,timestamptz) FROM ae_replay_writer;
REVOKE INSERT(replay_key,expires_at), SELECT(replay_key) ON ae_replay_private.claims FROM ae_replay_writer;
REVOKE USAGE ON SCHEMA ae_replay_private FROM ae_replay_writer;
COMMIT;
