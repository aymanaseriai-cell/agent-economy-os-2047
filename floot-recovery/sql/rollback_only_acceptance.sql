-- For isolated Rebuild only: wrap the exact candidate in BEGIN/ROLLBACK.
begin;
create table public.recovery_evidence_receipts (
  receipt_id uuid primary key default gen_random_uuid(),
  owner_id uuid not null,
  created_at timestamptz not null default now(),
  fixture text not null check (fixture in ('pass','fail')),
  verdict boolean not null,
  policy_sha256 text not null check (policy_sha256 ~ '^[0-9a-f]{64}$'),
  artifact_sha256 text not null check (artifact_sha256 ~ '^[0-9a-f]{64}$'),
  constraint recovery_fixture_verdict_match check (verdict = (fixture = 'pass')),
  unique (owner_id, fixture, policy_sha256, artifact_sha256)
);
alter table public.recovery_evidence_receipts enable row level security;
alter table public.recovery_evidence_receipts force row level security;
revoke all privileges on public.recovery_evidence_receipts from public, anon, authenticated, service_role;
grant select (receipt_id, created_at, fixture, verdict, policy_sha256, artifact_sha256)
  on public.recovery_evidence_receipts to authenticated;
create policy recovery_receipts_select_own_nonanonymous
  on public.recovery_evidence_receipts for select to authenticated
  using (owner_id=(select auth.uid()) and (select auth.jwt()->'is_anonymous')='false'::jsonb);

insert into public.recovery_evidence_receipts(owner_id, fixture, verdict, policy_sha256, artifact_sha256) values
 ('10000000-0000-4000-8000-000000000001','pass',true,repeat('a',64),repeat('b',64)),
 ('20000000-0000-4000-8000-000000000002','fail',false,repeat('a',64),repeat('c',64));
do $$
begin
 if has_any_column_privilege('anon','public.recovery_evidence_receipts','select')
 or has_column_privilege('authenticated','public.recovery_evidence_receipts','owner_id','select')
 or has_table_privilege('authenticated','public.recovery_evidence_receipts','insert')
 or has_any_column_privilege('authenticated','public.recovery_evidence_receipts','insert')
 or has_any_column_privilege('authenticated','public.recovery_evidence_receipts','update')
 or has_table_privilege('authenticated','public.recovery_evidence_receipts','delete')
 or has_any_column_privilege('service_role','public.recovery_evidence_receipts','select')
 then raise exception 'Unexpected privileges'; end if;
end $$;
set local role authenticated;
do $$
declare v text[]; n bigint;
begin
 perform set_config('request.jwt.claims', '{"sub":"10000000-0000-4000-8000-000000000001","role":"authenticated","is_anonymous":false}',true);
 select array_agg(fixture) into v from public.recovery_evidence_receipts;
 if v is distinct from array['pass'] then raise exception 'A: incorrect rows'; end if;
 perform set_config('request.jwt.claims', '{"sub":"20000000-0000-4000-8000-000000000002","role":"authenticated","is_anonymous":false}',true);
 select array_agg(fixture) into v from public.recovery_evidence_receipts;
 if v is distinct from array['fail'] then raise exception 'B: incorrect rows'; end if;
 perform set_config('request.jwt.claims', '{"sub":"10000000-0000-4000-8000-000000000001","role":"authenticated","is_anonymous":true}',true);
 select count(receipt_id) into n from public.recovery_evidence_receipts;
 if n<>0 then raise exception 'Anonymous received rows'; end if;
 perform set_config('request.jwt.claims', '{"sub":"10000000-0000-4000-8000-000000000001","role":"authenticated"}',true);
 select count(receipt_id) into n from public.recovery_evidence_receipts;
 if n<>0 then raise exception 'Missing nonanonymous claim received rows'; end if;
end $$;
rollback;
select current_setting('server_version') as engine, to_regclass('public.recovery_evidence_receipts') is null as candidate_rolled_back, 'ownership and privilege assertions passed' as result;
