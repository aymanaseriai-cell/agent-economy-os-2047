-- Review only: additive migration for closed staging after independent review.
-- Existing contexts are intentionally unbound and must be refused by the Auth route.
BEGIN;
CREATE ROLE ae_challenge_issuer NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
ALTER TABLE ae_challenge_private.registered_challenges ADD COLUMN session_id uuid;
GRANT SELECT(session_id) ON ae_challenge_private.registered_challenges TO ae_challenge_reader;
GRANT USAGE ON SCHEMA ae_challenge_private TO ae_challenge_issuer;
GRANT INSERT(user_id,contract_id,audience,task_id,nonce,public_key_b64url,issued_at,expires_at,session_id)
 ON ae_challenge_private.registered_challenges TO ae_challenge_issuer;
CREATE POLICY issuer_insert_bound ON ae_challenge_private.registered_challenges
 FOR INSERT TO ae_challenge_issuer WITH CHECK (session_id IS NOT NULL AND revoked_at IS NULL
 AND issued_at<=statement_timestamp() AND expires_at>statement_timestamp()
 AND user_id ~ '^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$');
-- Existing guard_revocation trigger already rejects all changes except one-way revoked_at.
-- No Auth table grants or policies; no LOGIN roles; no public API access.
COMMIT;
