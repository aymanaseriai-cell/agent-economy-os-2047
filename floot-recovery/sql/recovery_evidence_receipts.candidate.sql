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
