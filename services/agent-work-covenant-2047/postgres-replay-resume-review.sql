-- REVIEW ONLY: pause writer and verify the trusted external checkpoint first.
-- Required session setting: ae_replay_review.expected_checkpoint. Never derive it from the restored ledger.
BEGIN ISOLATION LEVEL READ COMMITTED;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '15s';
LOCK TABLE ae_replay_private.claims IN SHARE ROW EXCLUSIVE MODE;
DO $continuity$
DECLARE
  expected text := current_setting('ae_replay_review.expected_checkpoint', true);
  expected_rows text := current_setting('ae_replay_review.expected_count', true);
  expected_digest text := current_setting('ae_replay_review.expected_digest', true);
  actual_rows bigint;
  actual_digest text;
BEGIN
  IF expected IS NULL OR expected !~ '^[0-9a-f]{64}$' THEN
    RAISE EXCEPTION 'replay_continuity_not_confirmed';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM ae_replay_private.claims WHERE replay_key = expected) THEN
    RAISE EXCEPTION 'replay_continuity_not_confirmed';
  END IF;
  IF expected_rows IS NULL OR expected_rows !~ '^[1-9][0-9]{0,5}$' OR
     expected_digest IS NULL OR expected_digest !~ '^[0-9a-f]{64}$' THEN
    RAISE EXCEPTION 'replay_manifest_not_confirmed';
  END IF;
  SELECT m.claim_count, m.digest_hex INTO STRICT actual_rows, actual_digest
    FROM ae_replay_private.review_manifest_v1() AS m;
  IF actual_rows <> expected_rows::bigint OR actual_digest <> expected_digest THEN
    RAISE EXCEPTION 'replay_manifest_not_confirmed';
  END IF;
END;
$continuity$;
GRANT USAGE ON SCHEMA ae_replay_private TO ae_replay_writer;
GRANT INSERT(replay_key,expires_at), SELECT(replay_key) ON ae_replay_private.claims TO ae_replay_writer;
GRANT EXECUTE ON FUNCTION ae_replay_private.reserve(text,timestamptz) TO ae_replay_writer;
COMMIT;
