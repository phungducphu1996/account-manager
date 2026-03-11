-- Run this after schema creation.

create or replace function public.is_admin()
returns boolean
language sql
stable
as $$
  select coalesce((auth.jwt() ->> 'app_role') = 'admin', false);
$$;

alter table public.users enable row level security;
alter table public.status_options enable row level security;
alter table public.proxies enable row level security;
alter table public.etsy_accounts enable row level security;

-- USERS

drop policy if exists users_admin_all on public.users;
create policy users_admin_all
on public.users
for all
to authenticated
using (public.is_admin())
with check (public.is_admin());

drop policy if exists users_select_own on public.users;
create policy users_select_own
on public.users
for select
to authenticated
using (id = auth.uid());

-- STATUS OPTIONS

drop policy if exists status_options_admin_all on public.status_options;
create policy status_options_admin_all
on public.status_options
for all
to authenticated
using (public.is_admin())
with check (public.is_admin());

drop policy if exists status_options_select_all on public.status_options;
create policy status_options_select_all
on public.status_options
for select
to authenticated
using (true);

-- PROXIES

drop policy if exists proxies_admin_all on public.proxies;
create policy proxies_admin_all
on public.proxies
for all
to authenticated
using (public.is_admin())
with check (public.is_admin());

-- ETSY ACCOUNTS

drop policy if exists etsy_accounts_admin_all on public.etsy_accounts;
create policy etsy_accounts_admin_all
on public.etsy_accounts
for all
to authenticated
using (public.is_admin())
with check (public.is_admin());

drop policy if exists etsy_accounts_select_own on public.etsy_accounts;
create policy etsy_accounts_select_own
on public.etsy_accounts
for select
to authenticated
using (assigned_user_id = auth.uid());

drop policy if exists etsy_accounts_update_own on public.etsy_accounts;
create policy etsy_accounts_update_own
on public.etsy_accounts
for update
to authenticated
using (assigned_user_id = auth.uid())
with check (assigned_user_id = auth.uid());

-- Column-level protection for non-admin users.
create or replace function public.enforce_etsy_account_user_update()
returns trigger
language plpgsql
as $$
begin
  -- Direct DB sessions without request JWT (e.g., backend service) are trusted.
  if current_setting('request.jwt.claim.role', true) is null then
    return new;
  end if;

  if public.is_admin() then
    return new;
  end if;

  if old.assigned_user_id is distinct from auth.uid() then
    raise exception 'You can only update your assigned accounts';
  end if;

  if new.mail is distinct from old.mail
     or new.pass is distinct from old.pass
     or new.account_type is distinct from old.account_type
     or new.info_acc is distinct from old.info_acc
     or new.assigned_user_id is distinct from old.assigned_user_id
     or new.proxy_id is distinct from old.proxy_id
  then
    raise exception 'Only status_id, note, two_fa, city_login are editable for users';
  end if;

  return new;
end;
$$;

drop trigger if exists trg_etsy_accounts_user_update_guard on public.etsy_accounts;
create trigger trg_etsy_accounts_user_update_guard
before update on public.etsy_accounts
for each row
execute function public.enforce_etsy_account_user_update();

-- PRIVILEGES (RLS still applies)
revoke all on all tables in schema public from anon;
revoke all on all tables in schema public from authenticated;

grant select, insert, update, delete on public.users to authenticated;
grant select, insert, update, delete on public.status_options to authenticated;
grant select, insert, update, delete on public.proxies to authenticated;
grant select, insert, update, delete on public.etsy_accounts to authenticated;
grant usage, select on all sequences in schema public to authenticated;
