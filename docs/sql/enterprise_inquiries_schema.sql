-- Reference snapshot for a fresh staging database; not an automatic migration.
-- Live migration versions: 20261128184653, 20261128184844, 20261128185018.
-- Do not rerun against the existing live table. No customer rows or secrets.
begin;
create table public.enterprise_inquiries (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  organization text not null check (char_length(organization) between 2 and 120),
  contact_email text not null check (char_length(contact_email) between 3 and 254),
  buyer_type text not null check (buyer_type in ('agent_builder','marketplace','fintech','wallet_provider','strategic_buyer','technology_partner','other')),
  agent_volume_band text not null check (agent_volume_band in ('exploring','1-99','100-999','1000+')),
  use_case text not null check (char_length(use_case) between 30 and 1000),
  consent_for_reply boolean not null check (consent_for_reply is true)
);
alter table public.enterprise_inquiries enable row level security;
alter table public.enterprise_inquiries force row level security;
revoke all on public.enterprise_inquiries from public, anon, authenticated;
grant select, insert, delete on public.enterprise_inquiries to service_role;

create unique index enterprise_inquiries_duplicate_guard
  on public.enterprise_inquiries (lower(btrim(contact_email)), md5(btrim(use_case)));
create index enterprise_inquiries_email_created_idx
  on public.enterprise_inquiries (lower(btrim(contact_email)), created_at desc);

create function public.guard_enterprise_inquiry_rate()
returns trigger language plpgsql set search_path = '' as $$
begin
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(lower(btrim(new.contact_email)), 0));
  if (select count(*) from public.enterprise_inquiries
      where lower(btrim(contact_email)) = lower(btrim(new.contact_email))
        and created_at > now() - interval '1 hour') >= 3 then
    raise exception 'inquiry rate exceeded' using errcode = 'P0001';
  end if;
  return new;
end;
$$;
revoke all on function public.guard_enterprise_inquiry_rate() from public, anon, authenticated;
create trigger enterprise_inquiry_rate_guard before insert on public.enterprise_inquiries
  for each row execute function public.guard_enterprise_inquiry_rate();
commit;
-- Verify on staging before use. This snapshot does not provide a public API,
-- cross-email abuse protection, data backups, or end-to-end HTTP validation.
