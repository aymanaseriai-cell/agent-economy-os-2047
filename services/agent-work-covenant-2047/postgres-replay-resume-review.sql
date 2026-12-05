-- REVIEW ONLY: pause writer and verify the trusted external checkpoint first.
-- Required session setting: ae_replay_review.expected_checkpoint. Never derive it from the restored ledger.
BEGIN;
SET LOCAL lock_timeout = '5s';
LOCK TABLE ae_replay_private.claims IN SHARE ROW EXCLUSIVE MODE;
DO $continuity$
DECLARE expected text := current_setting('ae_replay_review.expected_checkpoint', true);
BEGIN
  IF expected IS NULL OR expected !~ '^[0-9a-f]{64} ON SCHEMA ae_replay_private TO ae_replay_writer;
GRANT INSERT(replay_key,expires_at), SELECT(replay_key) ON ae_replay_private.claims TO ae_replay_writer;
GRANT EXECUTE ON FUNCTION ae_replay_private.reserve(text,timestamptz) TO ae_replay_writer;
COMMIT;
 THEN
    RAISE EXCEPTION 'replay_continuity_not_confirmed';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM ae_replay_private.claims WHERE replay_key = expected) THEN
    RAISE EXCEPTION 'replay_continuity_not_confirmed';
  END IF;
END;
$continuity$;
GRANT USAGE ON SCHEMA ae_replay_private TO ae_replay_writer;
GRANT INSERT(replay_key,expires_at), SELECT(replay_key) ON ae_replay_private.claims TO ae_replay_writer;
GRANT EXECUTE ON FUNCTION ae_replay_private.reserve(text,timestamptz) TO ae_replay_writer;
COMMIT;
