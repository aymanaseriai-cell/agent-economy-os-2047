-- REVIEW ONLY. Isolated disposable CI or explicitly reviewed staging migration.
-- Registration/revocation is an administrative responsibility; no public API.
BEGIN;
CREATE ROLE ae_challenge_reader NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
CREATE SCHEMA ae_challenge_private;
REVOKE ALL ON SCHEMA ae_challenge_private FROM PUBLIC;
CREATE TABLE ae_challenge_private.registered_challenges (
 nonce text PRIMARY KEY CHECK (nonce ~ '^[A-Za-z0-9_-]{22,128}$'),
 user_id text NOT NULL CHECK (user_id ~ '^[A-Za-z0-9_-]{1,128}$'),
 contract_id text NOT NULL CHECK (contract_id ~ '^[a-f0-9]{64}$'),
 audience text NOT NULL CHECK (audience ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$'),
 task_id text NOT NULL CHECK (task_id ~ '^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$'),
 public_key_b64url text NOT NULL CHECK (public_key_b64url ~ '^[A-Za-z0-9_-]{43}$'),
 issued_at timestamptz NOT NULL CHECK (isfinite(issued_at) AND issued_at=date_trunc('second',issued_at)),
 expires_at timestamptz NOT NULL CHECK (isfinite(expires_at) AND expires_at=date_trunc('second',expires_at)),
 revoked_at timestamptz CHECK (revoked_at IS NULL OR isfinite(revoked_at)),
 CHECK (expires_at>issued_at AND expires_at-issued_at<=interval '10 minutes')
);
REVOKE ALL ON TABLE ae_challenge_private.registered_challenges FROM PUBLIC;
ALTER TABLE ae_challenge_private.registered_challenges ENABLE ROW LEVEL SECURITY;
CREATE POLICY active_reader ON ae_challenge_private.registered_challenges
 FOR SELECT TO ae_challenge_reader USING (revoked_at IS NULL AND issued_at<=statement_timestamp() AND expires_at>statement_timestamp());
GRANT USAGE ON SCHEMA ae_challenge_private TO ae_challenge_reader;
GRANT SELECT(nonce,user_id,contract_id,audience,task_id,public_key_b64url,issued_at,expires_at,revoked_at)
 ON ae_challenge_private.registered_challenges TO ae_challenge_reader;
-- No access for replay writer or public/API roles; no mutation for registry reader.
-- Registry context is immutable; a trusted owner may revoke only once.
-- Transaction-scoped lock shares the namespace used by atomic verifier.
CREATE FUNCTION ae_challenge_private.guard_revocation()
RETURNS trigger LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog AS $guard$
BEGIN
 IF TG_OP='DELETE' THEN RAISE EXCEPTION 'registered_challenge_delete_forbidden'; END IF;
 IF (to_jsonb(NEW)-'revoked_at') IS DISTINCT FROM (to_jsonb(OLD)-'revoked_at')
   OR OLD.revoked_at IS NOT NULL OR NEW.revoked_at IS NULL THEN
   RAISE EXCEPTION 'registered_challenge_immutable';
 END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended(OLD.nonce,2047001));
 RETURN NEW;
END;
$guard$;
REVOKE ALL ON FUNCTION ae_challenge_private.guard_revocation() FROM PUBLIC;
CREATE TRIGGER guard_registered_challenge_mutation
 BEFORE UPDATE OR DELETE ON ae_challenge_private.registered_challenges
 FOR EACH ROW EXECUTE FUNCTION ae_challenge_private.guard_revocation();
COMMIT;
