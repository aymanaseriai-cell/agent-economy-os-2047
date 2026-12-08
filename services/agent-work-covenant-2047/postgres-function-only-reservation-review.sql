-- REVIEW ONLY, isolated environment. No login or activation.
-- Keep the legacy pause/resume ACLs authoritative; the routine owner inherits
-- ONLY the existing writer grants and its RLS policy, not BYPASSRLS or ownership.
BEGIN;
CREATE ROLE ae_reservation_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT NOBYPASSRLS;
CREATE ROLE ae_reservation_caller NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT ae_replay_writer TO ae_reservation_owner WITH INHERIT TRUE, SET FALSE;
CREATE SCHEMA ae_reservation_private;
REVOKE ALL ON SCHEMA ae_reservation_private FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA ae_reservation_private TO ae_reservation_owner;
GRANT USAGE ON SCHEMA ae_reservation_private TO ae_reservation_caller;
GRANT ae_reservation_owner TO CURRENT_USER WITH INHERIT FALSE, SET TRUE;
SET LOCAL ROLE ae_reservation_owner;
CREATE FUNCTION ae_reservation_private.reserve(p_key text,p_expiry timestamptz)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog
AS $reserve$
BEGIN
 IF p_key IS NULL OR p_key !~ '^[a-f0-9]{64}$' OR p_expiry IS NULL OR NOT isfinite(p_expiry)
 OR p_expiry<=clock_timestamp() OR p_expiry>clock_timestamp()+interval '10 minutes'
 THEN RAISE EXCEPTION 'invalid_reservation'; END IF;
 RETURN ae_replay_private.reserve(p_key,p_expiry);
END;
$reserve$;
REVOKE ALL ON FUNCTION ae_reservation_private.reserve(text,timestamptz) FROM PUBLIC;
DO $acl$
DECLARE r text;
BEGIN
 FOR r IN SELECT rolname::text FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role') LOOP
  EXECUTE format('REVOKE ALL ON FUNCTION ae_reservation_private.reserve(text,timestamptz) FROM %I',r);
 END LOOP;
END $acl$;
GRANT EXECUTE ON FUNCTION ae_reservation_private.reserve(text,timestamptz) TO ae_reservation_caller;
RESET ROLE;
REVOKE CREATE ON SCHEMA ae_reservation_private FROM ae_reservation_owner;
GRANT ae_reservation_owner TO CURRENT_USER WITH INHERIT FALSE, SET FALSE;
DO $acl$
DECLARE r text;
BEGIN
 FOR r IN SELECT rolname::text FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role') LOOP
  EXECUTE format('REVOKE ALL ON SCHEMA ae_reservation_private FROM %I',r);
 END LOOP;
END $acl$;
COMMIT;
