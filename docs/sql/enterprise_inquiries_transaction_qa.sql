-- Authorized staging database only. All synthetic writes are rolled back.
-- Run the complete script in one SQL session, not individual statements.
-- No secrets, external network, live HTTP authentication, or payment.
BEGIN;
SET LOCAL ROLE service_role;
DO $qa$
DECLARE
  email text := 'qa-intake-tx-' || gen_random_uuid()::text || '@example.invalid';
  base text := 'Synthetic transaction-only evidence workflow for verification ';
  n integer;
BEGIN
  BEGIN
    INSERT INTO public.enterprise_inquiries(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
    VALUES ('Synthetic QA',email,'agent_builder','exploring',base||'first case',true);
    BEGIN
      INSERT INTO public.enterprise_inquiries(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic QA',email,'agent_builder','exploring',base||'first case',true);
      RAISE EXCEPTION 'duplicate accepted unexpectedly';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    BEGIN
      INSERT INTO public.enterprise_inquiries(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic QA',email,'agent_builder','exploring',base||'no consent',false);
      RAISE EXCEPTION 'consent violation accepted unexpectedly';
    EXCEPTION WHEN check_violation THEN NULL; END;
    INSERT INTO public.enterprise_inquiries(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
    VALUES ('Synthetic QA',email,'agent_builder','exploring',base||'second case',true),
           ('Synthetic QA',email,'agent_builder','exploring',base||'third case',true);
    BEGIN
      INSERT INTO public.enterprise_inquiries(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply)
      VALUES ('Synthetic QA',email,'agent_builder','exploring',base||'fourth case',true);
      RAISE EXCEPTION USING ERRCODE='Z0002', MESSAGE='rate guard did not reject';
    EXCEPTION WHEN SQLSTATE 'P0001' THEN
      IF SQLERRM <> 'inquiry rate exceeded' THEN RAISE; END IF;
    END;
    SELECT count(*) INTO n FROM public.enterprise_inquiries WHERE contact_email=email;
    IF n<>3 THEN RAISE EXCEPTION 'unexpected synthetic count: %', n; END IF;
    RAISE EXCEPTION USING ERRCODE='Z0001', MESSAGE='rollback successful synthetic QA';
  EXCEPTION WHEN SQLSTATE 'Z0001' THEN
    IF SQLERRM <> 'rollback successful synthetic QA' THEN RAISE; END IF;
  END;
  IF EXISTS (SELECT 1 FROM public.enterprise_inquiries WHERE contact_email=email) THEN
    RAISE EXCEPTION 'synthetic cleanup failed';
  END IF;
END
$qa$;
ROLLBACK;
SELECT 'service-role insert, duplicate rejection, consent rejection, fourth-inquiry rejection and rollback completed' AS result;
-- Independently verify in a separate query:
-- SELECT count(*) FROM public.enterprise_inquiries
-- WHERE contact_email LIKE 'qa-intake-tx-%@example.invalid';
