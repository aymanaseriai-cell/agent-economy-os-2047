-- REVIEW ONLY: verify retained ledger freshness and restricted role membership first.
BEGIN;
GRANT USAGE ON SCHEMA ae_replay_private TO ae_replay_writer;
GRANT INSERT(replay_key,expires_at), SELECT(replay_key) ON ae_replay_private.claims TO ae_replay_writer;
GRANT EXECUTE ON FUNCTION ae_replay_private.reserve(text,timestamptz) TO ae_replay_writer;
COMMIT;
