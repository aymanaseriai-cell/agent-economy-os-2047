-- REVIEW ONLY: private, service-to-database session oracle.
-- Requires an independently reviewed owner with existing authorized Auth reads.
-- No changes to Auth tables, grants, RLS or policies. No public RPC or LOGIN.
-- The trusted server MUST authenticate JWT claims before using this oracle.
-- Session existence is not equivalent to full JWT authentication or authorization.
BEGIN;
CREATE ROLE ae_session_checker NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
CREATE SCHEMA ae_session_private;
REVOKE ALL ON SCHEMA ae_session_private FROM PUBLIC;
CREATE FUNCTION ae_session_private.session_active(p_session_id uuid,p_user_id uuid)
RETURNS boolean LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog
AS $oracle$
 SELECT CASE WHEN p_session_id IS NOT NULL AND p_user_id IS NOT NULL
 AND pg_catalog.pg_has_role(session_user,'ae_session_checker','USAGE')
 THEN EXISTS(SELECT 1 FROM auth.sessions s
 WHERE s.id=p_session_id AND s.user_id=p_user_id
 AND (s.not_after IS NULL OR s.not_after>statement_timestamp()))
 ELSE false END
$oracle$;
REVOKE ALL ON FUNCTION ae_session_private.session_active(uuid,uuid) FROM PUBLIC;
-- Also revoke default ACLs for API roles where present (native CI has none).
DO $acl$
DECLARE r text;
BEGIN
 FOR r IN SELECT rolname::text FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role') LOOP
  EXECUTE format('REVOKE ALL ON SCHEMA ae_session_private FROM %I',r);
  EXECUTE format('REVOKE ALL ON FUNCTION ae_session_private.session_active(uuid,uuid) FROM %I',r);
 END LOOP;
END $acl$;
GRANT USAGE ON SCHEMA ae_session_private TO ae_session_checker;
GRANT EXECUTE ON FUNCTION ae_session_private.session_active(uuid,uuid) TO ae_session_checker;
COMMIT;
