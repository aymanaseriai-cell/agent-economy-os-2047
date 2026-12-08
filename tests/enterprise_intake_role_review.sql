\set ON_ERROR_STOP on
-- Disposable PostgreSQL fixture only. Not a Supabase migration or a deployment.
BEGIN;
CREATE ROLE review_intake_writer NOLOGIN NOSUPERUSER NOBYPASSRLS NOINHERIT;
CREATE ROLE review_intake_guard NOLOGIN NOSUPERUSER NOBYPASSRLS NOINHERIT;
CREATE SCHEMA review_intake;
REVOKE ALL ON SCHEMA review_intake FROM PUBLIC;
GRANT USAGE ON SCHEMA review_intake TO review_intake_writer, review_intake_guard;
CREATE TABLE review_intake.inquiries (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  created_at timestamptz NOT NULL DEFAULT now(),
  organization text NOT NULL CHECK (char_length(organization) BETWEEN 2 AND 120),
  contact_email text NOT NULL CHECK (char_length(contact_email) BETWEEN 3 AND 254),
  buyer_type text NOT NULL CHECK (buyer_type IN ('agent_builder','marketplace','fintech','wallet_provider','strategic_buyer','technology_partner','other')),
  agent_volume_band text NOT NULL CHECK (agent_volume_band IN ('exploring','1-99','100-999','1000+')),
  use_case text NOT NULL CHECK (char_length(use_case) BETWEEN 30 AND 1000),
  consent_for_reply boolean NOT NULL CHECK (consent_for_reply IS TRUE)
);
-- Match the two non-primary indexes observed in the hosted catalog.
CREATE UNIQUE INDEX enterprise_inquiries_duplicate_guard ON review_intake.inquiries (lower(btrim(contact_email)), md5(btrim(use_case)));
CREATE INDEX enterprise_inquiries_email_created_idx ON review_intake.inquiries (lower(btrim(contact_email)), created_at DESC);
CREATE TABLE review_intake.payment_sentinel (marker text NOT NULL);
INSERT INTO review_intake.payment_sentinel VALUES ('fictional-test-only');
ALTER TABLE review_intake.inquiries ENABLE ROW LEVEL SECURITY;
ALTER TABLE review_intake.inquiries FORCE ROW LEVEL SECURITY;
ALTER TABLE review_intake.payment_sentinel ENABLE ROW LEVEL SECURITY;
ALTER TABLE review_intake.payment_sentinel FORCE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA review_intake FROM PUBLIC;
GRANT INSERT (organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
  ON review_intake.inquiries TO review_intake_writer;
CREATE POLICY writer_insert ON review_intake.inquiries FOR INSERT TO review_intake_writer
  WITH CHECK (consent_for_reply IS TRUE);
CREATE FUNCTION review_intake.rate_guard() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path TO '' AS $guard$
BEGIN
  -- The count after the lock needs a fresh snapshot. Reject untested isolation
  -- modes rather than allowing a stale snapshot to defeat the rate limit.
  IF pg_catalog.current_setting('transaction_isolation') <> 'read committed' THEN
    RAISE EXCEPTION 'unsupported intake transaction isolation' USING ERRCODE='0A000';
  END IF;
  PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(lower(btrim(NEW.contact_email)), 0));
  IF (SELECT count(*) FROM review_intake.inquiries
      WHERE lower(btrim(contact_email))=lower(btrim(NEW.contact_email))
      AND created_at > now()-interval '1 hour') >= 3 THEN
    RAISE EXCEPTION 'inquiry rate exceeded' USING ERRCODE='P0001';
  END IF;
  RETURN NEW;
END;
$guard$;
REVOKE ALL ON FUNCTION review_intake.rate_guard() FROM PUBLIC;
CREATE TRIGGER rate_guard BEFORE INSERT ON review_intake.inquiries
  FOR EACH ROW EXECUTE FUNCTION review_intake.rate_guard();

-- Prove the existing invoker design fails when direct SELECT is removed.
SET LOCAL ROLE review_intake_writer;
DO $test$
BEGIN
  BEGIN
    INSERT INTO review_intake.inquiries (organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic','qa@example.invalid','other','exploring','Fictional fixture for offline role verification.',true);
    RAISE EXCEPTION 'expected invoker permission failure';
  EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'PASS: invoker guard requires SELECT';
  END;
END;
$test$;
RESET ROLE;

-- Evaluate a trigger-only helper owned by a non-login, non-bypass role.
-- Its privileges are limited to two columns; no app caller may EXECUTE it.
GRANT SELECT (contact_email,created_at) ON review_intake.inquiries TO review_intake_guard;
CREATE POLICY guard_read ON review_intake.inquiries FOR SELECT TO review_intake_guard USING (true);
GRANT CREATE ON SCHEMA review_intake TO review_intake_guard;
ALTER FUNCTION review_intake.rate_guard() OWNER TO review_intake_guard;
REVOKE CREATE ON SCHEMA review_intake FROM review_intake_guard;
ALTER FUNCTION review_intake.rate_guard() SECURITY DEFINER;

SET LOCAL ROLE review_intake_writer;
DO $test$
BEGIN
  FOR i IN 1..3 LOOP
    INSERT INTO review_intake.inquiries (organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic', CASE WHEN i=2 THEN ' QA@example.invalid ' ELSE 'qa@example.invalid' END,
       'other','exploring','Fictional fixture for offline role verification. Case '||i::text,true);
  END LOOP;
  BEGIN
    INSERT INTO review_intake.inquiries (organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic','qa@example.invalid','other','exploring','Fictional fixture for offline role verification.',true);
    RAISE EXCEPTION 'rate guard unexpectedly permitted fourth insert';
  EXCEPTION WHEN SQLSTATE 'P0001' THEN
    IF SQLERRM <> 'inquiry rate exceeded' THEN RAISE; END IF;
    RAISE NOTICE 'PASS: fourth normalized-email insert denied';
  END;
  INSERT INTO review_intake.inquiries (organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
    VALUES ('Synthetic','other@example.invalid','other','exploring','Fictional fixture for offline role verification.',true);
  RAISE NOTICE 'PASS: independent synthetic email permitted';
  BEGIN
    INSERT INTO review_intake.inquiries (organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic',' OTHER@example.invalid ','other','exploring',' Fictional fixture for offline role verification. ',true);
    RAISE EXCEPTION 'duplicate unexpectedly accepted';
  EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'PASS: duplicate normalized email and use case rejected before rate threshold';
  END;

  IF has_any_column_privilege(current_user,'review_intake.inquiries','SELECT')
     OR has_any_column_privilege(current_user,'review_intake.inquiries','UPDATE')
     OR has_table_privilege(current_user,'review_intake.inquiries','DELETE')
     OR has_table_privilege(current_user,'review_intake.inquiries','TRUNCATE')
     OR has_column_privilege(current_user,'review_intake.inquiries','created_at','INSERT')
     OR has_column_privilege(current_user,'review_intake.inquiries','id','INSERT')
     OR has_function_privilege(current_user,'review_intake.rate_guard()','EXECUTE')
     OR has_table_privilege(current_user,'review_intake.payment_sentinel','SELECT')
     OR has_table_privilege(current_user,'review_intake.payment_sentinel','INSERT')
     OR has_table_privilege(current_user,'review_intake.payment_sentinel','UPDATE')
     OR has_table_privilege(current_user,'review_intake.payment_sentinel','DELETE') THEN
    RAISE EXCEPTION 'unexpected writer privilege';
  END IF;
  BEGIN
    PERFORM contact_email FROM review_intake.inquiries;
    RAISE EXCEPTION 'writer read unexpectedly permitted';
  EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'PASS: direct contact read denied';
  END;
  BEGIN
    PERFORM marker FROM review_intake.payment_sentinel;
    RAISE EXCEPTION 'writer payment read unexpectedly permitted';
  EXCEPTION WHEN insufficient_privilege THEN
    RAISE NOTICE 'PASS: payment sentinel read denied';
  END;
  RAISE NOTICE 'PASS: writer ACL boundaries';
END;
$test$;
RESET ROLE;

SET LOCAL ROLE review_intake_guard;
DO $test$
BEGIN
  IF has_any_column_privilege(current_user,'review_intake.inquiries','INSERT')
     OR has_any_column_privilege(current_user,'review_intake.inquiries','UPDATE')
     OR has_table_privilege(current_user,'review_intake.inquiries','DELETE')
     OR has_table_privilege(current_user,'review_intake.payment_sentinel','SELECT')
     OR has_column_privilege(current_user,'review_intake.inquiries','use_case','SELECT') THEN
    RAISE EXCEPTION 'unexpected guard privilege';
  END IF;
  IF NOT has_column_privilege(current_user,'review_intake.inquiries','contact_email','SELECT')
     OR NOT has_column_privilege(current_user,'review_intake.inquiries','created_at','SELECT') THEN
    RAISE EXCEPTION 'guard missing necessary columns';
  END IF;
  RAISE NOTICE 'PASS: guard limited to rate-check columns';
END;
$test$;
RESET ROLE;
DO $test$
BEGIN
  IF (SELECT count(*) FROM review_intake.inquiries) <> 4 THEN
    RAISE EXCEPTION 'unexpected synthetic row count';
  END IF;
  RAISE NOTICE 'PASS: exactly four synthetic rows';
END;
$test$;
ROLLBACK;
SELECT 'PASS: fixture transaction rolled back' AS result
WHERE NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='review_intake');
DO $test$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname='review_intake')
     OR EXISTS (SELECT 1 FROM pg_roles WHERE rolname IN ('review_intake_writer','review_intake_guard')) THEN
    RAISE EXCEPTION 'fixture cleanup incomplete';
  END IF;
END;
$test$;
