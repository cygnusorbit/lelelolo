-- 0046: Team and Driver mode, part 1 (Phase 35A). Plan: Release 1.5, "Vendor's own drivers and team" (Pro "Team").
-- A vendor invites a driver by phone number or by a QR code. The driver signs in to the vendor app with their own phone, accepts, and becomes
-- role 'driver'. One driver belongs to one vendor's Team at a time. Assigning orders and the driver's own screens come in Phase 36.
-- Both tables are closed: the apps use the functions below only. Limits (my call, change here): 10 drivers per Team, 20 open invitations, 7 days to accept.

create table team_members (
  vendor_id uuid not null references vendors(id) on delete cascade,
  driver_id uuid not null references profiles(id) on delete cascade,
  joined_at timestamptz not null default now(),
  primary key (vendor_id, driver_id)
);
create unique index team_members_one_team_per_driver on team_members (driver_id);

create table team_invites (
  id uuid primary key default gen_random_uuid(),
  vendor_id uuid not null references vendors(id) on delete cascade,
  token text not null unique default substr(replace(gen_random_uuid()::text, '-', ''), 1, 16) check (token ~ '^[0-9a-f]{16}$'),
  phone text check (phone is null or phone ~ '^[0-9]{8,15}$'),           -- digits only; null = a QR invitation anyone with the code can accept (once)
  status text not null default 'open' check (status in ('open', 'accepted', 'revoked')),
  expires_at timestamptz not null default now() + interval '7 days',
  accepted_by uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now()
);
create index team_invites_vendor on team_invites (vendor_id, status);

alter table team_members enable row level security;
alter table team_invites enable row level security;
revoke all on team_members, team_invites from anon, authenticated;

-- ===== Phone helpers: digits only, and "the same number" however it is written (0800000001, +66 80 000 0001, 66800000001) =====
create function app.digits(p text) returns text language sql immutable set search_path = public as $$
  select regexp_replace(coalesce(p, ''), '[^0-9]', '', 'g')
$$;
create function app.same_phone(a text, b text) returns boolean language sql immutable set search_path = public as $$
  select length(ltrim(app.digits(a), '0')) >= 8 and length(ltrim(app.digits(b), '0')) >= 8 and (
    ltrim(app.digits(a), '0') = ltrim(app.digits(b), '0')
    or right(ltrim(app.digits(b), '0'), length(ltrim(app.digits(a), '0'))) = ltrim(app.digits(a), '0')
    or right(ltrim(app.digits(a), '0'), length(ltrim(app.digits(b), '0'))) = ltrim(app.digits(b), '0'))
$$;
-- A shop that was really set up: a name, or sent for approval, or published, or with offers or orders. A new vendor-app sign-up only has an empty row.
create function app.has_shop(p_id uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from vendors v where v.id = p_id and (btrim(v.shop_name) <> '' or v.approval_status::text <> 'draft' or v.published
    or exists (select 1 from offers o where o.vendor_id = v.id) or exists (select 1 from orders o where o.vendor_id = v.id)))
$$;
revoke all on function app.digits(text), app.same_phone(text, text), app.has_shop(uuid) from public, anon, authenticated;

-- ===== The vendor side =====
create function public.create_team_invite(p_phone text default null) returns text
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); v vendors%rowtype; d text := nullif(app.digits(p_phone), ''); t text;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = caller;
  if v.id is null or not v.approved then raise exception 'only approved vendors can invite a driver'; end if;
  if not app.is_pro(caller) then raise exception 'this is a Pro feature'; end if;
  if btrim(coalesce(p_phone, '')) <> '' and (d is null or length(d) not between 8 and 15) then raise exception 'write the phone number with 8 to 15 digits'; end if;
  if (select count(*) from team_members where vendor_id = caller) >= 10 then raise exception 'your Team is full'; end if;
  if d is not null then update team_invites set status = 'revoked' where vendor_id = caller and status = 'open' and phone = d; end if;
  if (select count(*) from team_invites where vendor_id = caller and status = 'open' and expires_at > now()) >= 20 then
    raise exception 'too many open invitations; cancel some first';
  end if;
  insert into team_invites (vendor_id, phone) values (caller, d) returning token into t;
  return t;
end $$;

create function public.revoke_team_invite(p_invite uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update team_invites set status = 'revoked' where id = p_invite and vendor_id = auth.uid() and status = 'open';
  if not found then raise exception 'invitation not found'; end if;
end $$;

create function public.my_team() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid();
begin
  if caller is null or not exists (select 1 from vendors where id = caller) then raise exception 'only vendors have a Team'; end if;
  return jsonb_build_object(
    'members', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone, 'joined_at', m.joined_at) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = caller), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'token', i.token, 'phone', i.phone, 'expires_at', i.expires_at, 'created_at', i.created_at) order by i.created_at desc)
                         from team_invites i where i.vendor_id = caller and i.status = 'open' and i.expires_at > now()), '[]'::jsonb));
end $$;

create function public.remove_team_member(p_driver uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from team_members where vendor_id = auth.uid() and driver_id = p_driver;
  if not found then raise exception 'that person is not on your Team'; end if;
  update profiles set role = 'vendor' where id = p_driver and role = 'driver';
  insert into vendors (id, franchise_id) select id, franchise_id from profiles where id = p_driver and role = 'vendor' and franchise_id is not null on conflict (id) do nothing;
end $$;

-- ===== The driver side =====
-- Invitations written for this person's phone number (the app offers them after sign-in).
create function public.my_team_invites_for_me() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role not in ('vendor', 'driver') or app.has_shop(caller) or exists (select 1 from team_members where driver_id = caller) then
    return '[]'::jsonb;
  end if;
  return coalesce((select jsonb_agg(jsonb_build_object('token', i.token, 'shop_name', v.shop_name) order by i.created_at desc)
                   from team_invites i join vendors v on v.id = i.vendor_id
                   where i.status = 'open' and i.expires_at > now() and i.phone is not null and v.approved and app.same_phone(i.phone, me.phone)), '[]'::jsonb);
end $$;

create function public.accept_team_invite(p_token text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; inv team_invites%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role not in ('vendor', 'driver') then raise exception 'a customer account cannot join a Team; sign in to the vendor app with another phone number'; end if;
  if app.has_shop(caller) then raise exception 'this phone already has a shop, so it cannot join a Team'; end if;
  if exists (select 1 from team_members where driver_id = caller) then raise exception 'you are already on a Team; leave it first'; end if;
  select * into inv from team_invites where token = p_token for update;
  if inv.id is null or inv.status <> 'open' or inv.expires_at <= now() then raise exception 'this invitation is not valid any more'; end if;
  if inv.phone is not null and not app.same_phone(inv.phone, me.phone) then raise exception 'this invitation is for another phone number'; end if;
  select * into v from vendors where id = inv.vendor_id;
  if v.id is null or not v.approved then raise exception 'this invitation is not valid any more'; end if;
  if (select count(*) from team_members where vendor_id = v.id) >= 10 then raise exception 'this Team is full'; end if;
  insert into team_members (vendor_id, driver_id) values (v.id, caller);
  update team_invites set status = 'accepted', accepted_by = caller where id = inv.id;
  update profiles set role = 'driver', franchise_id = v.franchise_id where id = caller;
  delete from vendors where id = caller;                    -- the empty shop row of a new sign-up; a driver is not a vendor
  return jsonb_build_object('vendor_id', v.id, 'shop_name', v.shop_name);
end $$;

create function public.my_driver_info() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare r jsonb;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select jsonb_build_object('vendor_id', v.id, 'shop_name', v.shop_name, 'joined_at', m.joined_at) into r
  from team_members m join vendors v on v.id = m.vendor_id where m.driver_id = auth.uid();
  return r;
end $$;

create function public.leave_team() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from team_members where driver_id = auth.uid();
  if not found then raise exception 'you are not on a Team'; end if;
  update profiles set role = 'vendor' where id = auth.uid() and role = 'driver';
  insert into vendors (id, franchise_id) select id, franchise_id from profiles where id = auth.uid() and role = 'vendor' and franchise_id is not null on conflict (id) do nothing;
end $$;

revoke all on function public.create_team_invite(text), public.revoke_team_invite(uuid), public.my_team(), public.remove_team_member(uuid),
  public.my_team_invites_for_me(), public.accept_team_invite(text), public.my_driver_info(), public.leave_team() from public, anon;
grant execute on function public.create_team_invite(text), public.revoke_team_invite(uuid), public.my_team(), public.remove_team_member(uuid),
  public.my_team_invites_for_me(), public.accept_team_invite(text), public.my_driver_info(), public.leave_team() to authenticated;
