
-- ===== 0001_core.sql =====
-- Lelelolo core schema. Every business table carries franchise_id (tenant). RLS decides visibility.
-- Requires Supabase's auth.uid(); tests stub it.

create schema if not exists app;

create type app.user_role as enum ('master','franchise','vendor','customer','driver','affiliate');
create type app.offer_type as enum ('service','product','expert_question','event','voucher');
create type app.service_location as enum ('at_customer','at_vendor','either','vendor_delivers','online');
create type app.order_status as enum ('requested','accepted','on_the_way','arrived','started','done','cancelled');
create type app.franchise_plan as enum ('standard','white_label');

create table franchises (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  plan app.franchise_plan not null default 'standard',
  is_master boolean not null default false,
  created_at timestamptz not null default now()
);

create table profiles (
  id uuid primary key,                       -- = auth.users.id
  role app.user_role not null default 'customer',
  franchise_id uuid references franchises(id),
  display_name text,
  phone text,
  created_at timestamptz not null default now()
);

-- Helpers read the caller's profile with definer rights so policies never recurse.
create function app.my_role() returns app.user_role language sql stable security definer set search_path = public as
$$ select role from profiles where id = auth.uid() $$;
create function app.my_franchise() returns uuid language sql stable security definer set search_path = public as
$$ select franchise_id from profiles where id = auth.uid() $$;
create function app.is_master() returns boolean language sql stable security definer set search_path = public as
$$ select coalesce((select role = 'master' from profiles where id = auth.uid()), false) $$;

create function app.is_staff_of(fid uuid) returns boolean language sql stable security definer set search_path = public as
$$ select coalesce((select role = 'franchise' and franchise_id = fid from profiles where id = auth.uid()), false) $$;

create table categories (
  id uuid primary key default gen_random_uuid(),
  group_name text not null,
  name text not null,
  allowed_offer_types app.offer_type[] not null default '{service}',
  instant_request boolean not null default false,
  active boolean not null default true
);

create table vendors (
  id uuid primary key references profiles(id),
  franchise_id uuid not null references franchises(id),
  shop_name text not null,
  category_id uuid references categories(id),
  approved boolean not null default false,
  published boolean not null default false,
  online boolean not null default false,
  lat double precision,
  lng double precision,
  created_at timestamptz not null default now()
);

create table offers (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id),
  category_id uuid not null references categories(id),
  type app.offer_type not null default 'service',
  title text not null,
  price_minor integer not null check (price_minor >= 0),
  currency char(3) not null default 'THB',
  service_location app.service_location not null default 'at_customer',
  active boolean not null default true
);

create table orders (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  customer_id uuid not null references profiles(id),
  vendor_id uuid not null references vendors(id),
  status app.order_status not null default 'requested',
  locked_price_minor integer not null check (locked_price_minor >= 0),
  approved_extras_minor integer not null default 0 check (approved_extras_minor >= 0),
  rounded_lat double precision,   -- shown to the vendor before acceptance
  rounded_lng double precision,
  proof_photo_count integer not null default 0,
  created_at timestamptz not null default now()
);

-- Exact customer location: vendor may read only after acceptance (anti-goal).
create table order_private_location (
  order_id uuid primary key references orders(id) on delete cascade,
  lat double precision not null,
  lng double precision not null
);

-- Vendor live position: customer may read only while the order is on_the_way (anti-goal).
create table vendor_live_location (
  order_id uuid primary key references orders(id) on delete cascade,
  lat double precision not null,
  lng double precision not null,
  updated_at timestamptz not null default now()
);

create table conversations (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  order_id uuid references orders(id)
);
create table conversation_members (
  conversation_id uuid references conversations(id) on delete cascade,
  user_id uuid references profiles(id),
  primary key (conversation_id, user_id)
);
create table messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references conversations(id) on delete cascade,
  sender_id uuid not null references profiles(id),
  body text not null,
  created_at timestamptz not null default now()
);

create table token_types (
  id uuid primary key default gen_random_uuid(),
  code text unique not null,
  name text not null,
  earnable boolean not null default true,
  spendable boolean not null default true,
  purchasable boolean not null default false,
  transferable boolean not null default false
);
create table token_ledger (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id),
  token_type_id uuid not null references token_types(id),
  amount integer not null,                 -- negative = spend/expiry/reversal
  fiat_value_minor integer not null,       -- value at the moment of the entry
  reason text not null,
  created_at timestamptz not null default now()
);

create table reward_rules (
  id uuid primary key default gen_random_uuid(),
  action text not null,
  audience text not null check (audience in ('customer','vendor','driver','franchise')),
  coins integer not null check (coins >= 0),
  once_per_user boolean not null default false,
  daily_cap integer,
  active boolean not null default true
);

create table fee_plans (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid references franchises(id),
  name text not null,
  model text not null check (model in ('free','subscription','commission','per_lead')),
  amount_minor integer not null default 0
);

-- ===== Order rules enforced in the database (mirrors packages/types/src/orders.ts) =====
create function app.enforce_order_rules() returns trigger language plpgsql as $$
declare caller uuid := auth.uid();
begin
  -- A customer (who is not the vendor and not master) may only cancel, and cannot touch proof counts.
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;
create trigger orders_rules before update on orders for each row execute function app.enforce_order_rules();

-- ===== Row-level security =====
alter table franchises enable row level security;
alter table profiles enable row level security;
alter table categories enable row level security;
alter table vendors enable row level security;
alter table offers enable row level security;
alter table orders enable row level security;
alter table order_private_location enable row level security;
alter table vendor_live_location enable row level security;
alter table conversations enable row level security;
alter table conversation_members enable row level security;
alter table messages enable row level security;
alter table token_types enable row level security;
alter table token_ledger enable row level security;
alter table reward_rules enable row level security;
alter table fee_plans enable row level security;

create policy franchises_read on franchises for select to authenticated
  using (app.is_master() or id = app.my_franchise());

create policy profiles_self on profiles for select to authenticated
  using (id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy profiles_self_update on profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid() and role = (select role from profiles where id = auth.uid()));

create policy categories_public on categories for select to anon, authenticated using (active);
create policy categories_master on categories for all to authenticated using (app.is_master()) with check (app.is_master());

-- Public map: only approved + published + online vendors are visible to everyone.
create policy vendors_public on vendors for select to anon, authenticated
  using (approved and published and online);
create policy vendors_own on vendors for select to authenticated
  using (id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy vendors_update_own on vendors for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid() and approved = (select approved from vendors where id = auth.uid()));
create policy vendors_franchise_approve on vendors for update to authenticated
  using (app.is_master() or app.is_staff_of(franchise_id))
  with check (app.is_master() or app.is_staff_of(franchise_id));

create policy offers_public on offers for select to anon, authenticated
  using (active and exists (select 1 from vendors v where v.id = offers.vendor_id and v.approved and v.published and v.online));
create policy offers_read_own on offers for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy offers_write_own on offers for all to authenticated
  using (vendor_id = auth.uid() or app.is_master())
  with check (vendor_id = auth.uid() or app.is_master());

create policy orders_party on orders for select to authenticated
  using (customer_id = auth.uid() or vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy orders_customer_insert on orders for insert to authenticated
  with check (customer_id = auth.uid() and status = 'requested');
create policy orders_vendor_update on orders for update to authenticated
  using (vendor_id = auth.uid() or customer_id = auth.uid() or app.is_master())
  with check (vendor_id = auth.uid() or customer_id = auth.uid() or app.is_master());

create policy private_loc_customer on order_private_location for all to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()))
  with check (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()));
create policy private_loc_vendor_after_accept on order_private_location for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.vendor_id = auth.uid() and o.status <> 'requested' and o.status <> 'cancelled'));

create policy live_loc_vendor_write on vendor_live_location for all to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.vendor_id = auth.uid() and o.status = 'on_the_way'))
  with check (exists (select 1 from orders o where o.id = order_id and o.vendor_id = auth.uid() and o.status = 'on_the_way'));
create policy live_loc_customer_read on vendor_live_location for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid() and o.status = 'on_the_way'));

create policy conv_member on conversations for select to authenticated
  using (exists (select 1 from conversation_members m where m.conversation_id = id and m.user_id = auth.uid()));
create policy conv_members_read on conversation_members for select to authenticated
  using (user_id = auth.uid());
create policy msg_read on messages for select to authenticated
  using (exists (select 1 from conversation_members m where m.conversation_id = messages.conversation_id and m.user_id = auth.uid()));
create policy msg_send on messages for insert to authenticated
  with check (sender_id = auth.uid() and exists (select 1 from conversation_members m where m.conversation_id = messages.conversation_id and m.user_id = auth.uid()));

create policy token_types_read on token_types for select to authenticated using (true);
create policy token_types_master on token_types for all to authenticated using (app.is_master()) with check (app.is_master());
-- Ledger: users read their own rows. No insert/update/delete policy => only the service role (Edge Functions) can write.
create policy ledger_own on token_ledger for select to authenticated using (user_id = auth.uid() or app.is_master());

create policy rules_master on reward_rules for all to authenticated using (app.is_master()) with check (app.is_master());
create policy fee_plans_master on fee_plans for all to authenticated using (app.is_master()) with check (app.is_master());
create policy fee_plans_read on fee_plans for select to authenticated using (franchise_id is null or franchise_id = app.my_franchise());

-- Table privileges (RLS still applies on top).
grant usage on schema app to anon, authenticated;
grant select on categories, vendors, offers to anon;
grant select, insert, update, delete on all tables in schema public to authenticated;
revoke insert, update, delete on token_ledger from authenticated;

-- ===== 0002_postgis_search.sql =====
-- NOT covered by automated tests (the test engine has no PostGIS). Verify with `supabase start` on a machine with Docker.
create extension if not exists postgis;

alter table vendors add column if not exists geog geography(Point, 4326)
  generated always as (case when lat is null or lng is null then null else st_setsrid(st_makepoint(lng, lat), 4326)::geography end) stored;
create index if not exists vendors_geog_idx on vendors using gist (geog);

-- Look Around: online, published vendors within a radius. SECURITY INVOKER so RLS still hides everyone else.
-- The searcher's location is a parameter only; it is never stored (anti-goal).
create or replace function nearby_vendors(search_lat double precision, search_lng double precision, radius_m integer, category_ids uuid[] default null)
returns table (id uuid, shop_name text, category_id uuid, distance_m double precision)
language sql stable security invoker as $$
  select v.id, v.shop_name, v.category_id,
         st_distance(v.geog, st_setsrid(st_makepoint(search_lng, search_lat), 4326)::geography) as distance_m
  from vendors v
  where v.geog is not null
    and st_dwithin(v.geog, st_setsrid(st_makepoint(search_lng, search_lat), 4326)::geography, radius_m)
    and (category_ids is null or v.category_id = any(category_ids))
  order by distance_m
$$;

-- Live counts per category for the chips, e.g. "Plumbing (12)": counts only online, published vendors.
create or replace function category_counts(search_lat double precision, search_lng double precision, radius_m integer)
returns table (category_id uuid, vendor_count bigint)
language sql stable security invoker as $$
  select v.category_id, count(*) from vendors v
  where v.geog is not null and v.category_id is not null
    and st_dwithin(v.geog, st_setsrid(st_makepoint(search_lng, search_lat), 4326)::geography, radius_m)
  group by v.category_id
$$;

-- ===== 0003_orders_booking_chat.sql =====
-- 0003: orders with items, time-slot booking, price lock hardening, extra charges, chat upgrades.
-- Follows docs/MASTER_PLAN.md section 6 (data model) and section 7 (Release 1).
-- Tested by packages/db-tests (in-process Postgres). Realtime publication is skipped when it does not exist.

-- ===== Columns =====
alter table franchises add column timezone text not null default 'Asia/Bangkok';
alter table vendors add column schedule jsonb not null default '[]'::jsonb;      -- [{weekday 0=Sun..6, start 'HH:MM', end 'HH:MM'}] in the franchise timezone
alter table offers add column duration_minutes integer check (duration_minutes is null or duration_minutes > 0);

create type app.payment_method as enum ('cash','bank_transfer','promptpay');
create type app.extra_status as enum ('proposed','approved','declined');

alter table orders
  add column payment_method app.payment_method not null default 'cash',
  add column booked_start timestamptz,
  add column booked_end timestamptz,
  add constraint orders_booking_range check ((booked_start is null) = (booked_end is null) and (booked_start is null or booked_end > booked_start));
create index orders_vendor_booked_idx on orders (vendor_id, booked_start);

-- What was ordered. A snapshot: later edits to an offer never change an existing order.
create table order_items (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references orders(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  offer_id uuid references offers(id),
  title text not null,
  price_minor integer not null check (price_minor >= 0),
  quantity integer not null check (quantity between 1 and 99)
);

-- Extra charges: the vendor proposes, ONLY the customer can approve (price lock).
create table order_extras (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references orders(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  description text not null check (char_length(description) between 1 and 200),
  amount_minor integer not null check (amount_minor > 0),
  status app.extra_status not null default 'proposed',
  created_at timestamptz not null default now(),
  decided_at timestamptz
);
create index order_extras_order_idx on order_extras (order_id);

alter table conversation_members add column last_read_at timestamptz;
alter table messages add column image_path text;
alter table messages add constraint messages_body_len check (char_length(body) between 1 and 2000);
create index messages_conv_created_idx on messages (conversation_id, created_at);

-- ===== Order rules (replaces the 0001 function; adds immutability + extras guard) =====
create or replace function app.enforce_order_rules() returns trigger language plpgsql as $$
declare caller uuid := auth.uid();
begin
  -- Who, where, when and how to pay never change after the order is placed (cancel and re-order instead).
  if caller is not null and not app.is_master() then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  -- Approved extras can only be changed by the extras trigger (nested), never by a direct update.
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  -- A customer (who is not the vendor and not master) may only cancel, and cannot touch proof counts.
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- One vendor cannot be double-booked. Definer rights so the check sees other customers' orders; a lock closes the race.
create function app.enforce_booking_free() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.booked_start is null or new.status = 'cancelled' then return new; end if;
  perform pg_advisory_xact_lock(hashtext(new.vendor_id::text));
  if exists (
    select 1 from orders o
    where o.vendor_id = new.vendor_id and o.id <> new.id and o.status <> 'cancelled' and o.booked_start is not null
      and tstzrange(o.booked_start, o.booked_end) && tstzrange(new.booked_start, new.booked_end)
  ) then
    raise exception 'that time slot is already booked';
  end if;
  return new;
end $$;
create trigger orders_booking_free before insert on orders for each row execute function app.enforce_booking_free();

-- ===== Extra charge rules =====
create function app.enforce_extra_rules() returns trigger language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; caller uuid := auth.uid();
begin
  select * into o from orders where id = new.order_id;
  if o.id is null then raise exception 'order not found'; end if;
  if tg_op = 'INSERT' then
    if caller is not null and caller <> o.vendor_id then raise exception 'only the provider can propose an extra charge'; end if;
    if o.status not in ('accepted','on_the_way','arrived','started') then raise exception 'extra charges can only be proposed on an active order'; end if;
    new.status := 'proposed'; new.decided_at := null; new.franchise_id := o.franchise_id;
    return new;
  end if;
  if old.status <> 'proposed' then raise exception 'this extra charge was already decided'; end if;
  if new.order_id is distinct from old.order_id or new.description is distinct from old.description
     or new.amount_minor is distinct from old.amount_minor or new.franchise_id is distinct from old.franchise_id then
    raise exception 'extra charge details cannot change';
  end if;
  if new.status = 'proposed' then raise exception 'choose approve or decline'; end if;
  if caller is not null and caller <> o.customer_id then raise exception 'only the customer can approve or decline an extra charge'; end if;
  if o.status in ('done','cancelled') then raise exception 'the order is closed'; end if;
  new.decided_at := now();
  return new;
end $$;
create trigger order_extras_rules before insert or update on order_extras for each row execute function app.enforce_extra_rules();

create function app.sync_extras_total() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update orders set approved_extras_minor =
    coalesce((select sum(amount_minor) from order_extras where order_id = new.order_id and status = 'approved'), 0)
  where id = new.order_id;
  return new;
end $$;
create trigger order_extras_sync after insert or update on order_extras for each row execute function app.sync_extras_total();

-- ===== Row-level security =====
alter table order_items enable row level security;
alter table order_extras enable row level security;

create policy items_party_read on order_items for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))));

create policy extras_party_read on order_extras for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))));
create policy extras_vendor_propose on order_extras for insert to authenticated
  with check (exists (select 1 from orders o where o.id = order_id and o.vendor_id = auth.uid()));
create policy extras_customer_decide on order_extras for update to authenticated
  using (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()))
  with check (exists (select 1 from orders o where o.id = order_id and o.customer_id = auth.uid()));

-- Orders are created ONLY through place_order() so the price is computed on the server, never sent by the app.
drop policy orders_customer_insert on orders;
revoke insert on orders from authenticated;
grant select, insert, update, delete on order_items, order_extras to authenticated;
revoke insert, update, delete on order_items from authenticated;

-- Members may update only their own last_read_at, never move themselves into another conversation.
revoke update on conversation_members from authenticated;
grant update (last_read_at) on conversation_members to authenticated;
create policy conv_members_update_own on conversation_members for update to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());

-- ===== RPC functions (public schema so the apps can call them) =====
create function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0;
  ends timestamptz; l_start timestamp; l_end timestamp; dow integer; smin integer; emin integer;
  new_id uuid; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can place orders'; end if;
  select * into v from vendors where id = p_vendor;
  if v.id is null or not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  if v.franchise_id is distinct from me.franchise_id then raise exception 'this provider is not in your area'; end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 or jsonb_array_length(p_items) > 20 then
    raise exception 'choose at least one service';
  end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then
    raise exception 'invalid location';
  end if;

  for item in select * from jsonb_array_elements(p_items) loop
    qty := (item->>'quantity')::integer;
    if qty is null or qty < 1 or qty > 99 then raise exception 'invalid quantity'; end if;
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    if off.id is null then raise exception 'service not found'; end if;
    total := total + off.price_minor * qty;
    minutes := minutes + coalesce(off.duration_minutes, 60) * qty;
  end loop;

  if p_start is not null then
    if p_start <= now() then raise exception 'choose a time in the future'; end if;
    ends := p_start + make_interval(mins => minutes);
    select * into fr from franchises where id = v.franchise_id;
    l_start := p_start at time zone fr.timezone;
    l_end := ends at time zone fr.timezone;
    if l_start::date <> l_end::date then raise exception 'a booking must finish on the same day'; end if;
    dow := extract(dow from l_start)::integer;
    smin := extract(hour from l_start)::integer * 60 + extract(minute from l_start)::integer;
    emin := extract(hour from l_end)::integer * 60 + extract(minute from l_end)::integer;
    if not exists (
      select 1 from jsonb_array_elements(v.schedule) s
      where (s->>'weekday')::integer = dow
        and smin >= split_part(s->>'start', ':', 1)::integer * 60 + split_part(s->>'start', ':', 2)::integer
        and emin <= split_part(s->>'end', ':', 1)::integer * 60 + split_part(s->>'end', ':', 2)::integer
    ) then
      raise exception 'the provider is not working at that time';
    end if;
  end if;

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng)
  values (v.franchise_id, caller, p_vendor, total, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, quantity)
    values (new_id, v.franchise_id, off.id, off.title, off.price_minor, (item->>'quantity')::integer);
  end loop;

  if p_lat is not null then
    insert into order_private_location (order_id, lat, lng) values (new_id, p_lat, p_lng);
  end if;

  -- Reuse a chat the two already have from before the order, otherwise open a new one.
  select c.id into conv from conversations c
  where c.order_id is null
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = p_vendor)
  order by c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id, order_id) values (v.franchise_id, new_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, p_vendor);
  else
    update conversations set order_id = new_id where id = conv;
  end if;
  return new_id;
end $$;

-- Chat before ordering: finds or opens the pre-order chat between the caller (a customer) and a provider.
create function public.open_conversation(p_vendor uuid) returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; v vendors%rowtype; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can start a chat'; end if;
  select * into v from vendors where id = p_vendor;
  if v.id is null or not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  if v.franchise_id is distinct from me.franchise_id then raise exception 'this provider is not in your area'; end if;
  select c.id into conv from conversations c
  where exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = p_vendor)
  order by (c.order_id is null) desc, c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id) values (v.franchise_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, p_vendor);
  end if;
  return conv;
end $$;

-- Busy time ranges of one provider in the caller's own franchise. No customer details are returned.
create function public.vendor_busy_slots(p_vendor uuid, p_from timestamptz, p_to timestamptz)
returns table (start_at timestamptz, end_at timestamptz) language sql stable security definer set search_path = public as $$
  select o.booked_start, o.booked_end from orders o
  join vendors v on v.id = o.vendor_id
  where o.vendor_id = p_vendor and o.status <> 'cancelled' and o.booked_start is not null
    and o.booked_end > p_from and o.booked_start < p_to
    and v.approved and v.published
    and (app.is_master() or v.franchise_id = app.my_franchise())
  order by o.booked_start
$$;

revoke all on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision) from public, anon;
revoke all on function public.open_conversation(uuid) from public, anon;
revoke all on function public.vendor_busy_slots(uuid, timestamptz, timestamptz) from public, anon;
grant execute on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision) to authenticated;
grant execute on function public.open_conversation(uuid) to authenticated;
grant execute on function public.vendor_busy_slots(uuid, timestamptz, timestamptz) to authenticated;

-- Live chat/orders in the apps (skipped where the realtime publication does not exist, e.g. the test engine).
do $$ begin
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table messages, orders, order_extras;
  end if;
end $$;

-- ===== 0004_signup_profiles.sql =====
-- 0004: every new sign-up gets a profile automatically (role customer or vendor, in the launch franchise).
-- A user can ask for 'vendor' when signing up; any other value (including 'master') becomes 'customer'.
-- Master and franchise staff accounts are created by hand in the Supabase dashboard (see readme.txt).
create function app.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  chosen text := coalesce(new.raw_user_meta_data->>'role', 'customer');
  fid uuid;
begin
  if chosen not in ('customer', 'vendor') then chosen := 'customer'; end if;
  -- Launch setup has one city franchise. When more exist, the signup flow must pass the city (later phase).
  select id into fid from franchises where not is_master order by created_at limit 1;
  insert into profiles (id, role, franchise_id, phone)
  values (new.id, chosen::app.user_role, fid, new.phone)
  on conflict (id) do nothing;
  return new;
end $$;

create trigger on_auth_user_created after insert on auth.users for each row execute function app.handle_new_user();

-- ===== Tenant isolation hardening =====
-- A person must not be able to move themselves (or their shop) into another franchise.
drop policy profiles_self_update on profiles;
create policy profiles_self_update on profiles for update to authenticated
  using (id = auth.uid())
  with check (
    id = auth.uid()
    and role = (select role from profiles where id = auth.uid())
    and franchise_id is not distinct from (select franchise_id from profiles where id = auth.uid())
  );

drop policy vendors_update_own on vendors;
create policy vendors_update_own on vendors for update to authenticated
  using (id = auth.uid())
  with check (
    id = auth.uid()
    and approved = (select approved from vendors where id = auth.uid())
    and franchise_id = (select franchise_id from vendors where id = auth.uid())
  );

-- An offer always belongs to the same franchise as its provider.
drop policy offers_write_own on offers;
create policy offers_write_own on offers for all to authenticated
  using (vendor_id = auth.uid() or app.is_master())
  with check (
    app.is_master()
    or (vendor_id = auth.uid() and franchise_id = (select franchise_id from vendors where id = auth.uid()))
  );

-- ===== 0005_vendor_shop_sync.sql =====
-- 0005: vendor shop sync (Phase 3b). A vendor's shop, hours, offers and profile photo live in Supabase.
-- Follows docs/MASTER_PLAN.md section 6 (Offer, Category) and section 7 (Vendors).
-- Tested by packages/db-tests (in-process Postgres). The storage part is skipped when the storage schema does not exist.

-- ===== Columns =====
create type app.approval_status as enum ('draft','pending','approved','rejected');

alter table vendors alter column shop_name set default '';
alter table vendors
  add column approval_status app.approval_status not null default 'draft',
  add column profile_photo_path text;
update vendors set approval_status = 'approved' where approved;

alter table offers
  add column price_is_from boolean not null default false,
  add column payment_methods app.payment_method[] not null default '{cash}',
  add constraint offers_payment_methods_nonempty check (cardinality(payment_methods) >= 1);

-- ===== Starting categories (admin can add more; same ids as packages/types/src/seed.ts) =====
insert into categories (id, group_name, name, instant_request) values
  ('00000000-0000-4000-8000-000000000101', 'Home services', 'Plumbing', true),
  ('00000000-0000-4000-8000-000000000102', 'Home services', 'Cleaning', false),
  ('00000000-0000-4000-8000-000000000103', 'Home services', 'Electrician', true),
  ('00000000-0000-4000-8000-000000000104', 'Health', 'Dentist', false)
on conflict (id) do nothing;

-- ===== Sign-up also creates the (empty) shop row for vendors =====
create or replace function app.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  chosen text := coalesce(new.raw_user_meta_data->>'role', 'customer');
  fid uuid;
begin
  if chosen not in ('customer', 'vendor') then chosen := 'customer'; end if;
  select id into fid from franchises where not is_master order by created_at limit 1;
  insert into profiles (id, role, franchise_id, phone)
  values (new.id, chosen::app.user_role, fid, new.phone)
  on conflict (id) do nothing;
  if chosen = 'vendor' and fid is not null then
    insert into vendors (id, franchise_id) values (new.id, fid) on conflict (id) do nothing;
  end if;
  return new;
end $$;

-- Vendors who signed up before this migration.
insert into vendors (id, franchise_id)
select p.id, p.franchise_id from profiles p
where p.role = 'vendor' and p.franchise_id is not null and not exists (select 1 from vendors v where v.id = p.id);

-- ===== Rules on the shop row =====
-- approved always follows approval_status. Only the franchise staff or Master may approve; a vendor may only
-- send a ready shop for approval (draft/rejected -> pending) or take it back (pending -> draft), and can only go
-- online once approved.
create function app.enforce_vendor_rules() returns trigger language plpgsql as $$
declare
  caller uuid := auth.uid();
  privileged boolean := caller is null or app.is_master() or (tg_op = 'UPDATE' and app.is_staff_of(old.franchise_id));
  missing text;
begin
  if tg_op = 'INSERT' then
    if new.approved and new.approval_status = 'draft' then new.approval_status := 'approved'; end if;
  elsif new.approved is distinct from old.approved and new.approval_status = old.approval_status then
    new.approval_status := case when new.approved then 'approved' else 'pending' end;
  end if;
  new.approved := (new.approval_status = 'approved');

  if tg_op = 'UPDATE' and not privileged then
    if new.franchise_id <> old.franchise_id then raise exception 'cannot change franchise'; end if;
    if new.approval_status is distinct from old.approval_status then
      if not (old.approval_status in ('draft','rejected','pending') and new.approval_status in ('draft','pending')) then
        raise exception 'only the franchise can approve a shop';
      end if;
    end if;
  end if;

  if new.approval_status = 'pending' and (tg_op = 'INSERT' or old.approval_status <> 'pending') then
    missing := case
      when btrim(new.shop_name) = '' then 'shop name'
      when new.category_id is null then 'category'
      when new.profile_photo_path is null then 'profile photo'
      when new.lat is null or new.lng is null then 'shop location'
      when jsonb_typeof(new.schedule) <> 'array' or jsonb_array_length(new.schedule) = 0 then 'weekly hours'
      when not exists (select 1 from offers o where o.vendor_id = new.id and o.active) then 'a service or product'
      else null end;
    if missing is not null then raise exception 'shop is not ready: add your %', missing; end if;
  end if;

  if tg_op = 'UPDATE' and not privileged and new.online and not old.online and not new.approved then
    raise exception 'shop must be approved before going online';
  end if;
  return new;
end $$;

create trigger vendors_rules before insert or update on vendors for each row execute function app.enforce_vendor_rules();

-- ===== Save the whole shop in one step =====
-- p_shop: { shopName, categoryId, lat, lng, schedule: [{weekday,start,end}],
--           offers: [{ id?, title, priceMinor, priceIsFrom, durationMinutes?, serviceLocation, paymentMethods[], active }] }
-- Offers that are no longer listed are hidden, never deleted, because old orders point to them.
-- Returns { offerIds: [...] } in the order sent.
create function public.save_vendor_shop(p_shop jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype;
  cat uuid := nullif(p_shop->>'categoryId', '')::uuid;
  sched jsonb := coalesce(p_shop->'schedule', '[]'::jsonb);
  offs jsonb := coalesce(p_shop->'offers', '[]'::jsonb);
  slot jsonb; o jsonb;
  oid uuid; kept uuid[] := '{}';
  pays app.payment_method[];
  dur integer;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if not found or me.role <> 'vendor' then raise exception 'only vendors can save a shop'; end if;
  if me.franchise_id is null then raise exception 'your account is not linked to a franchise yet'; end if;
  if jsonb_typeof(sched) <> 'array' or jsonb_typeof(offs) <> 'array' then raise exception 'invalid shop data'; end if;
  if jsonb_array_length(offs) > 200 then raise exception 'too many offers'; end if;
  if cat is not null and not exists (select 1 from categories where id = cat and active) then raise exception 'unknown category'; end if;
  if jsonb_array_length(offs) > 0 and cat is null then raise exception 'choose a category first'; end if;

  for slot in select * from jsonb_array_elements(sched) loop
    if (slot->>'weekday') !~ '^[0-6]$'
       or (slot->>'start') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'end') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'start') >= (slot->>'end') then
      raise exception 'invalid weekly hours';
    end if;
  end loop;

  insert into vendors (id, franchise_id, shop_name, category_id, lat, lng, schedule, published)
  values (caller, me.franchise_id, btrim(coalesce(p_shop->>'shopName', '')), cat,
          nullif(p_shop->>'lat', '')::double precision, nullif(p_shop->>'lng', '')::double precision, sched, true)
  on conflict (id) do update set
    shop_name = excluded.shop_name, category_id = excluded.category_id,
    lat = excluded.lat, lng = excluded.lng, schedule = excluded.schedule, published = true;

  for o in select * from jsonb_array_elements(offs) loop
    if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
    if (o->>'priceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
    select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
    if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
    dur := nullif(o->>'durationMinutes', '')::integer;
    oid := nullif(o->>'id', '')::uuid;
    if oid is not null then
      update offers set title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
        price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
        service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
        active = coalesce((o->>'active')::boolean, true), category_id = cat
      where id = oid and vendor_id = caller;
      if not found then raise exception 'unknown offer'; end if;
    else
      insert into offers (franchise_id, vendor_id, category_id, title, price_minor, price_is_from, duration_minutes, service_location, payment_methods, active)
      values (me.franchise_id, caller, cat, btrim(o->>'title'), (o->>'priceMinor')::integer,
              coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
              coalesce((o->>'active')::boolean, true))
      returning id into oid;
    end if;
    kept := kept || oid;
  end loop;

  update offers set active = false where vendor_id = caller and active and not (id = any(kept));
  return jsonb_build_object('offerIds', to_jsonb(kept));
end $$;

revoke all on function public.save_vendor_shop(jsonb) from public, anon;
grant execute on function public.save_vendor_shop(jsonb) to authenticated;

-- The photo path may only point inside the vendor's own folder of the vendor-photos bucket.
create function public.set_vendor_photo(p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only vendors can set a shop photo'; end if;
  if p_path is null or p_path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  update vendors set profile_photo_path = p_path where id = auth.uid();
end $$;
revoke all on function public.set_vendor_photo(text) from public, anon;
grant execute on function public.set_vendor_photo(text) to authenticated;

-- A vendor may no longer set the photo path directly (it must pass set_vendor_photo).
revoke update on vendors from authenticated;
grant update (shop_name, category_id, lat, lng, schedule, published, online, approved, approval_status) on vendors to authenticated;

-- ===== Storage: public profile photos, each vendor writes only inside their own folder =====
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('vendor-photos', 'vendor-photos', true) on conflict (id) do nothing;
    execute $p$create policy vendor_photos_read on storage.objects for select to anon, authenticated using (bucket_id = 'vendor-photos')$p$;
    execute $p$create policy vendor_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy vendor_photos_update on storage.objects for update to authenticated
      using (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy vendor_photos_delete on storage.objects for delete to authenticated
      using (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
  end if;
end $$;

-- ===== 0006_requests_tracking_photos.sql =====
-- 0006: Request now, live tracking clean-up, proof photos, chat photos, idle-vendor expiry (Phase 5).
-- Follows docs/MASTER_PLAN.md section 7 (Customers: Request now, delivery-style tracking; Trust: photo proof).
-- Tested by packages/db-tests (in-process Postgres). Storage and realtime parts are skipped when those do not exist.

-- ===== Helpers =====
create function app.distance_m(lat1 double precision, lng1 double precision, lat2 double precision, lng2 double precision)
returns double precision language sql immutable as $$
  select 2 * 6371000 * asin(least(1, sqrt(
    power(sin(radians(lat2 - lat1) / 2), 2) + cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2))))
$$;

create function app.is_uuid_text(v text) returns boolean language sql immutable as $$
  select v ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
$$;

-- ===== Proof, before and after photos =====
create type app.photo_kind as enum ('before','after','proof');

create table order_photos (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references orders(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  kind app.photo_kind not null,
  path text not null unique,
  taken_by uuid not null references profiles(id),
  taken_at timestamptz not null default now(),
  lat double precision,            -- where the photo was taken (stamped with the photo, shown to both sides)
  lng double precision
);
create index order_photos_order_idx on order_photos (order_id);
alter table order_photos enable row level security;
create policy order_photos_read on order_photos for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid()))
         or app.is_master() or app.is_staff_of(franchise_id));
grant select on order_photos to authenticated;

create function public.add_order_photo(p_order uuid, p_kind app.photo_kind, p_path text, p_lat double precision default null, p_lng double precision default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or o.vendor_id <> caller then raise exception 'only the provider can add photos to this order'; end if;
  if o.status not in ('arrived','started') then raise exception 'photos can be added once you have arrived and until the job is done'; end if;
  if p_path is null or p_path !~ ('^' || p_order::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if (select count(*) from order_photos where order_id = p_order) >= 30 then raise exception 'too many photos on this order'; end if;
  insert into order_photos (order_id, franchise_id, kind, path, taken_by, lat, lng)
  values (p_order, o.franchise_id, p_kind, p_path, caller, p_lat, p_lng) returning id into new_id;
  return new_id;
end $$;
revoke all on function public.add_order_photo(uuid, app.photo_kind, text, double precision, double precision) from public, anon;
grant execute on function public.add_order_photo(uuid, app.photo_kind, text, double precision, double precision) to authenticated;

-- The proof count is only ever the number of proof photos: set by this trigger, never by an app.
create function app.sync_proof_count() returns trigger language plpgsql security definer set search_path = public as $$
begin
  update orders set proof_photo_count = (select count(*) from order_photos p where p.order_id = new.order_id and p.kind = 'proof') where id = new.order_id;
  return new;
end $$;
create trigger order_photos_count after insert on order_photos for each row execute function app.sync_proof_count();

create function app.guard_proof_count() returns trigger language plpgsql as $$
begin
  if new.proof_photo_count is distinct from old.proof_photo_count and pg_trigger_depth() < 2 and auth.uid() is not null and not app.is_master() then
    raise exception 'proof photos are counted from uploads';
  end if;
  return new;
end $$;
create trigger orders_proof_guard before update on orders for each row execute function app.guard_proof_count();

-- ===== Live tracking: the vendor's location row disappears the moment the order leaves "on the way" =====
create function app.drop_live_location() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if old.status = 'on_the_way' and new.status <> 'on_the_way' then delete from vendor_live_location where order_id = new.id; end if;
  return new;
end $$;
create trigger orders_drop_live after update of status on orders for each row execute function app.drop_live_location();

-- ===== Chat photos =====
alter table messages drop constraint messages_body_len;
alter table messages add constraint messages_body_len check (char_length(body) <= 2000 and (char_length(body) >= 1 or image_path is not null));
create function app.check_message_image() returns trigger language plpgsql as $$
begin
  if new.image_path is not null and new.image_path !~ ('^' || new.conversation_id::text || '/[A-Za-z0-9._-]{1,100}$') then
    raise exception 'invalid photo path';
  end if;
  return new;
end $$;
create trigger messages_image_check before insert on messages for each row execute function app.check_message_image();

-- ===== Request now =====
create type app.request_status as enum ('open','matched','cancelled');
create type app.request_offer_status as enum ('offered','chosen','declined','withdrawn');

-- How the search widens (design: Request now). Constants live here until admin settings exist (Phase 6).
create function app.request_radius_m(created timestamptz) returns integer language sql stable as $$
  select case when now() < created + interval '2 minutes' then 3000 when now() < created + interval '4 minutes' then 5000 else 10000 end
$$;

create table service_requests (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  customer_id uuid not null references profiles(id),
  category_id uuid not null references categories(id),
  note text not null default '' check (char_length(note) <= 500),
  budget_minor integer check (budget_minor is null or budget_minor >= 0),
  payment_method app.payment_method not null default 'cash',
  rounded_lat double precision not null,
  rounded_lng double precision not null,
  status app.request_status not null default 'open',
  order_id uuid references orders(id),
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '10 minutes'
);
create index service_requests_open_idx on service_requests (franchise_id, category_id) where status = 'open';

create table request_private_location (
  request_id uuid primary key references service_requests(id) on delete cascade,
  lat double precision not null,
  lng double precision not null
);

create table request_offers (
  id uuid primary key default gen_random_uuid(),
  request_id uuid not null references service_requests(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id),
  price_minor integer not null check (price_minor >= 0),
  eta_minutes integer not null check (eta_minutes between 1 and 600),
  status app.request_offer_status not null default 'offered',
  created_at timestamptz not null default now(),
  unique (request_id, vendor_id)
);

alter table service_requests enable row level security;
alter table request_private_location enable row level security;
alter table request_offers enable row level security;

create policy requests_customer on service_requests for select to authenticated
  using (customer_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy request_loc_customer on request_private_location for select to authenticated
  using (exists (select 1 from service_requests r where r.id = request_id and r.customer_id = auth.uid()));
create policy request_offers_parties on request_offers for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id)
         or exists (select 1 from service_requests r where r.id = request_id and r.customer_id = auth.uid()));
grant select on service_requests, request_private_location, request_offers to authenticated;

-- Can this provider see and answer this request right now? (approved, online, same area, same category, inside the radius)
create function app.vendor_can_answer(p_vendor uuid, p_request uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (
    select 1 from service_requests r join vendors v on v.id = p_vendor
    where r.id = p_request and r.status = 'open' and now() < r.expires_at
      and v.approved and v.published and v.online and v.lat is not null and v.lng is not null
      and v.franchise_id = r.franchise_id and v.category_id = r.category_id
      and app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng) <= app.request_radius_m(r.created_at)
  )
$$;

create function public.create_request(
  p_category uuid, p_note text, p_budget_minor integer, p_payment app.payment_method, p_lat double precision, p_lng double precision
) returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can make a request'; end if;
  if me.franchise_id is null then raise exception 'your account is not linked to a franchise yet'; end if;
  if not exists (select 1 from categories where id = p_category and active and instant_request) then raise exception 'this service cannot be requested instantly'; end if;
  if p_lat is null or p_lng is null or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if char_length(coalesce(p_note, '')) > 500 then raise exception 'note too long'; end if;
  if (select count(*) from service_requests where customer_id = caller and status = 'open' and now() < expires_at) >= 3 then
    raise exception 'too many open requests';
  end if;
  insert into service_requests (franchise_id, customer_id, category_id, note, budget_minor, payment_method, rounded_lat, rounded_lng)
  values (me.franchise_id, caller, p_category, coalesce(btrim(p_note), ''), p_budget_minor, p_payment,
          round(p_lat::numeric, 2)::double precision, round(p_lng::numeric, 2)::double precision)
  returning id into new_id;
  insert into request_private_location (request_id, lat, lng) values (new_id, p_lat, p_lng);
  return new_id;
end $$;

-- What a provider sees: the rounded area only, never the exact address.
create function public.open_requests_for_vendor()
returns table (id uuid, category_id uuid, note text, budget_minor integer, payment_method app.payment_method,
               rounded_lat double precision, rounded_lng double precision, distance_m integer, created_at timestamptz, expires_at timestamptz,
               my_offer_status app.request_offer_status, my_offer_id uuid)
language sql stable security definer set search_path = public as $$
  select r.id, r.category_id, r.note, r.budget_minor, r.payment_method, r.rounded_lat, r.rounded_lng,
         round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer, r.created_at, r.expires_at, o.status, o.id
  from service_requests r
  join vendors v on v.id = auth.uid()
  left join request_offers o on o.request_id = r.id and o.vendor_id = v.id
  where app.vendor_can_answer(v.id, r.id)
  order by r.created_at desc
$$;

create function public.respond_to_request(p_request uuid, p_price_minor integer, p_eta_minutes integer)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); v vendors%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = caller;
  if v.id is null then raise exception 'only providers can answer requests'; end if;
  if not app.vendor_can_answer(caller, p_request) then raise exception 'this request is no longer open to you'; end if;
  if p_price_minor is null or p_price_minor < 0 or p_price_minor > 100000000 then raise exception 'invalid price'; end if;
  if p_eta_minutes is null or p_eta_minutes not between 1 and 600 then raise exception 'invalid arrival time'; end if;
  insert into request_offers (request_id, franchise_id, vendor_id, price_minor, eta_minutes)
  values (p_request, v.franchise_id, caller, p_price_minor, p_eta_minutes)
  on conflict (request_id, vendor_id) do update set price_minor = excluded.price_minor, eta_minutes = excluded.eta_minutes, status = 'offered'
    where request_offers.status in ('offered','withdrawn')
  returning id into new_id;
  if new_id is null then raise exception 'this request is no longer open to you'; end if;
  return new_id;
end $$;

create function public.withdraw_request_offer(p_offer uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update request_offers set status = 'withdrawn' where id = p_offer and vendor_id = auth.uid() and status = 'offered';
  if not found then raise exception 'offer not found'; end if;
end $$;

-- Offers on my request, with the shop name and how far away the provider is (from the rounded point).
create function public.request_offers_for(p_request uuid)
returns table (id uuid, vendor_id uuid, shop_name text, price_minor integer, eta_minutes integer, distance_m integer, created_at timestamptz)
language sql stable security definer set search_path = public as $$
  select o.id, o.vendor_id, v.shop_name, o.price_minor, o.eta_minutes,
         case when v.lat is null then null else round(app.distance_m(v.lat, v.lng, r.rounded_lat, r.rounded_lng))::integer end, o.created_at
  from request_offers o
  join service_requests r on r.id = o.request_id
  join vendors v on v.id = o.vendor_id
  where o.request_id = p_request and o.status = 'offered' and r.customer_id = auth.uid()
  order by o.price_minor, o.eta_minutes
$$;

-- The customer picks one offer: it becomes an accepted order at that price. Exact location is shared only now.
create function public.choose_request_offer(p_offer uuid) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid(); o request_offers%rowtype; r service_requests%rowtype; v vendors%rowtype;
  cat text; priv request_private_location%rowtype; new_id uuid; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from request_offers where id = p_offer;
  if o.id is null then raise exception 'offer not found'; end if;
  select * into r from service_requests where id = o.request_id for update;
  if r.customer_id <> caller then raise exception 'offer not found'; end if;
  if r.status <> 'open' or now() >= r.expires_at then raise exception 'this request is no longer open'; end if;
  if o.status <> 'offered' then raise exception 'this offer is no longer available'; end if;
  select * into v from vendors where id = o.vendor_id;
  if not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  select name into cat from categories where id = r.category_id;
  select * into priv from request_private_location where request_id = r.id;

  insert into orders (franchise_id, customer_id, vendor_id, status, locked_price_minor, payment_method, rounded_lat, rounded_lng)
  values (r.franchise_id, r.customer_id, o.vendor_id, 'accepted', o.price_minor, r.payment_method, r.rounded_lat, r.rounded_lng)
  returning id into new_id;
  insert into order_items (order_id, franchise_id, title, price_minor, quantity)
  values (new_id, r.franchise_id, left(cat || case when r.note = '' then '' else ': ' || r.note end, 200), o.price_minor, 1);
  insert into order_private_location (order_id, lat, lng) values (new_id, priv.lat, priv.lng);

  select c.id into conv from conversations c
  where c.order_id is null
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = o.vendor_id)
  order by c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id, order_id) values (r.franchise_id, new_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, o.vendor_id);
  else
    update conversations set order_id = new_id where id = conv;
  end if;

  update request_offers set status = case when id = p_offer then 'chosen' else 'declined' end::app.request_offer_status
    where request_id = r.id and status = 'offered';
  update service_requests set status = 'matched', order_id = new_id where id = r.id;
  return new_id;
end $$;

create function public.cancel_request(p_request uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update service_requests set status = 'cancelled' where id = p_request and customer_id = auth.uid() and status = 'open';
  if not found then raise exception 'request not found'; end if;
  update request_offers set status = 'declined' where request_id = p_request and status = 'offered';
end $$;

-- ===== Idle providers go offline on their own =====
alter table vendors add column last_seen_at timestamptz;
create function app.touch_online() returns trigger language plpgsql as $$
begin
  if new.online and (tg_op = 'INSERT' or not old.online) then new.last_seen_at := now(); end if;
  return new;
end $$;
create trigger vendors_touch_online before insert or update on vendors for each row execute function app.touch_online();

create function public.vendor_heartbeat() returns void language sql security definer set search_path = public as $$
  update vendors set last_seen_at = now() where id = auth.uid() and online
$$;

create function app.expire_idle_vendors(p_minutes integer default 30) returns integer language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  update vendors set online = false where online and coalesce(last_seen_at, '-infinity') < now() - make_interval(mins => p_minutes);
  get diagnostics n = row_count;
  return n;
end $$;
revoke all on function app.expire_idle_vendors(integer) from public, anon, authenticated;

do $$ begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('lelelolo-expire-idle-vendors', '*/5 * * * *', 'select app.expire_idle_vendors(30)');
  end if;
end $$;

-- ===== Grants =====
revoke all on function public.create_request(uuid, text, integer, app.payment_method, double precision, double precision) from public, anon;
revoke all on function public.open_requests_for_vendor() from public, anon;
revoke all on function public.respond_to_request(uuid, integer, integer) from public, anon;
revoke all on function public.withdraw_request_offer(uuid) from public, anon;
revoke all on function public.request_offers_for(uuid) from public, anon;
revoke all on function public.choose_request_offer(uuid) from public, anon;
revoke all on function public.cancel_request(uuid) from public, anon;
revoke all on function public.vendor_heartbeat() from public, anon;
grant execute on function public.create_request(uuid, text, integer, app.payment_method, double precision, double precision) to authenticated;
grant execute on function public.open_requests_for_vendor() to authenticated;
grant execute on function public.respond_to_request(uuid, integer, integer) to authenticated;
grant execute on function public.withdraw_request_offer(uuid) to authenticated;
grant execute on function public.request_offers_for(uuid) to authenticated;
grant execute on function public.choose_request_offer(uuid) to authenticated;
grant execute on function public.cancel_request(uuid) to authenticated;
grant execute on function public.vendor_heartbeat() to authenticated;

-- ===== Storage: private buckets for order photos and chat photos =====
create function app.order_folder_access(folder text, vendor_only boolean) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from orders o where o.id = folder::uuid
      and (o.vendor_id = auth.uid() or (not vendor_only and (o.customer_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))))
  ) else false end
$$;
create function app.chat_folder_access(folder text) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from conversation_members m where m.conversation_id = folder::uuid and m.user_id = auth.uid()
  ) else false end
$$;

do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('order-photos', 'order-photos', false), ('chat-photos', 'chat-photos', false) on conflict (id) do nothing;
    execute $p$create policy order_photos_read on storage.objects for select to authenticated
      using (bucket_id = 'order-photos' and app.order_folder_access((storage.foldername(name))[1], false))$p$;
    execute $p$create policy order_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'order-photos' and app.order_folder_access((storage.foldername(name))[1], true))$p$;
    execute $p$create policy chat_photos_read on storage.objects for select to authenticated
      using (bucket_id = 'chat-photos' and app.chat_folder_access((storage.foldername(name))[1]))$p$;
    execute $p$create policy chat_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'chat-photos' and app.chat_folder_access((storage.foldername(name))[1]))$p$;
  end if;
  if exists (select 1 from pg_publication where pubname = 'supabase_realtime') then
    alter publication supabase_realtime add table service_requests, request_offers, order_photos, vendor_live_location;
  end if;
end $$;

-- ===== 0007_rewards_affiliates_admin.sql =====
-- 0007: rewards (coins), affiliates and referrals, and the master/franchise admin functions the website uses.
-- Everything money-like is written only by functions below; apps and the website cannot insert into these tables directly.

-- ===== Master manages franchises and who runs them =====
create policy franchises_master_write on franchises for all to authenticated
  using (app.is_master()) with check (app.is_master());

-- Master gives someone a franchise-staff, affiliate or customer role. Providers and the master account itself are never changed here.
create function public.set_user_role(p_user uuid, p_role app.user_role, p_franchise uuid) returns void
language plpgsql security definer set search_path = public as $$
declare target profiles%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can change roles'; end if;
  if p_role not in ('franchise', 'affiliate', 'customer') then raise exception 'this role cannot be set here'; end if;
  select * into target from profiles where id = p_user;
  if target.id is null then raise exception 'user not found'; end if;
  if target.role not in ('customer', 'franchise', 'affiliate') then raise exception 'this account type cannot be changed'; end if;
  if p_role = 'franchise' then
    if p_franchise is null or not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
    update profiles set role = 'franchise', franchise_id = p_franchise where id = p_user;
  else
    update profiles set role = p_role where id = p_user;
  end if;
end $$;

-- ===== Rewards =====
-- One active rule per action and audience. The Master creates the COIN token type and the rules in the admin website.
create unique index reward_rules_one_active on reward_rules (action, audience) where active;

-- Gives coins for an action if an active rule says so. Honours once_per_user and daily_cap (max awards per day, UTC).
-- Does nothing when no COIN token type exists yet, so rewards are off until the Master turns them on.
create function app.award(p_user uuid, p_action text, p_audience text) returns void
language plpgsql security definer set search_path = public as $$
declare coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select * into r from reward_rules where active and action = p_action and audience = p_audience;
  if r.id is null or r.coins <= 0 then return; end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag) then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values (p_user, coin, r.coins, 0, tag);
end $$;
revoke all on function app.award(uuid, text, text) from public, anon, authenticated;

-- ===== Affiliates and referrals (docs/MASTER_PLAN.md: the Master approves affiliates; providers who sign up with a code are linked
-- to the affiliate; when they pay a subscription the affiliate earns a commission that is pending, then approved, then paid manually) =====
create table affiliates (
  id uuid primary key references profiles(id),
  franchise_id uuid not null references franchises(id),
  code text not null unique check (code ~ '^[A-Z0-9]{6,12}$'),
  approved boolean not null default false,                                       -- the code works only after the Master approves
  commission_bps integer not null default 0 check (commission_bps between 0 and 2000), -- 100 = 1%
  created_at timestamptz not null default now()
);
create table referrals (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  referred_user_id uuid not null unique references profiles(id), -- first code used wins: one affiliate per sign-up
  created_at timestamptz not null default now(),
  check (affiliate_id <> referred_user_id)
);
create table affiliate_commissions (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  referral_id uuid not null references referrals(id),
  source text not null unique,                 -- the payment this came from (for example an invoice id): one commission per payment
  payment_minor integer not null check (payment_minor > 0),
  amount_minor integer not null check (amount_minor > 0),
  status text not null default 'pending' check (status in ('pending', 'approved', 'paid', 'void')),
  created_at timestamptz not null default now(),
  approved_at timestamptz,
  paid_at timestamptz
);
alter table affiliates enable row level security;
alter table referrals enable row level security;
alter table affiliate_commissions enable row level security;

create policy affiliates_read on affiliates for select to authenticated
  using (id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy referrals_read on referrals for select to authenticated
  using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy commissions_read on affiliate_commissions for select to authenticated
  using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
revoke insert, update, delete on affiliates, referrals, affiliate_commissions from authenticated;
grant select on affiliates, referrals, affiliate_commissions to authenticated;

-- Anyone in a franchise can apply. Returns their code; calling again returns the same code. It works once the Master approves.
create function public.apply_affiliate() returns text language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; new_code text; tries integer := 0;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.franchise_id is null then raise exception 'only people in a franchise can become affiliates'; end if;
  select code into new_code from affiliates where id = caller;
  if new_code is not null then return new_code; end if;
  loop
    new_code := upper(substr(md5(random()::text || clock_timestamp()::text || caller::text), 1, 8));
    begin
      insert into affiliates (id, franchise_id, code) values (caller, me.franchise_id, new_code);
      return new_code;
    exception when unique_violation then
      tries := tries + 1;
      if tries > 5 then raise exception 'could not create a code, please try again'; end if;
    end;
  end loop;
end $$;

-- The Master approves an affiliate and sets the commission rate (0 to 20 percent).
create function public.approve_affiliate(p_affiliate uuid, p_bps integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can approve affiliates'; end if;
  if p_bps is null or p_bps not between 0 and 2000 then raise exception 'rate must be between 0 and 20 percent'; end if;
  update affiliates set approved = true, commission_bps = p_bps where id = p_affiliate;
  if not found then raise exception 'affiliate not found'; end if;
end $$;

-- A provider who is not approved yet links themselves to an affiliate with the code. Same franchise only, never your own code, once.
create function public.use_referral_code(p_code text) returns void language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; aff affiliates%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  select * into v from vendors where id = caller;
  if me.id is null or v.id is null then raise exception 'only providers can use an affiliate code'; end if;
  select * into aff from affiliates where code = upper(trim(coalesce(p_code, ''))) and franchise_id = me.franchise_id and approved;
  if aff.id is null then raise exception 'code not found'; end if;
  if aff.id = caller then raise exception 'you cannot use your own code'; end if;
  if exists (select 1 from referrals where referred_user_id = caller) then raise exception 'you already used a code'; end if;
  if v.approved then raise exception 'codes can only be used before your shop is approved'; end if;
  insert into referrals (franchise_id, affiliate_id, referred_user_id) values (me.franchise_id, aff.id, caller);
end $$;

-- Called with the Master's rights when a referred provider pays a subscription (by hand now, by the payment webhook later).
-- Commission = payment x the affiliate's rate. One commission per payment source. Nothing happens for providers nobody referred.
create function public.record_commission(p_referred uuid, p_payment_minor integer, p_source text) returns uuid
language plpgsql security definer set search_path = public as $$
declare ref referrals%rowtype; aff affiliates%rowtype; amount integer; new_id uuid;
begin
  if not app.is_master() then raise exception 'only the master account can record commissions'; end if;
  if p_payment_minor is null or p_payment_minor <= 0 then raise exception 'invalid payment amount'; end if;
  if p_source is null or trim(p_source) = '' then raise exception 'a payment reference is required'; end if;
  select * into ref from referrals where referred_user_id = p_referred;
  if ref.id is null then return null; end if;
  select * into aff from affiliates where id = ref.affiliate_id;
  amount := floor(p_payment_minor::numeric * aff.commission_bps / 10000)::integer;
  if amount <= 0 then return null; end if;
  insert into affiliate_commissions (franchise_id, affiliate_id, referral_id, source, payment_minor, amount_minor)
  values (ref.franchise_id, ref.affiliate_id, ref.id, trim(p_source), p_payment_minor, amount)
  on conflict (source) do nothing returning id into new_id;
  return new_id;
end $$;

-- After the refund window the Master approves pending commissions, then records the payout once paid outside the app.
create function public.approve_commissions(p_affiliate uuid) returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  if not app.is_master() then raise exception 'only the master account can approve commissions'; end if;
  with moved as (
    update affiliate_commissions set status = 'approved', approved_at = now() where affiliate_id = p_affiliate and status = 'pending' returning amount_minor
  ) select coalesce(sum(amount_minor), 0)::integer into total from moved;
  return total;
end $$;

create function public.mark_commissions_paid(p_affiliate uuid) returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  with moved as (
    update affiliate_commissions set status = 'paid', paid_at = now() where affiliate_id = p_affiliate and status = 'approved' returning amount_minor
  ) select coalesce(sum(amount_minor), 0)::integer into total from moved;
  return total;
end $$;

create function public.void_commission(p_commission uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can void commissions'; end if;
  update affiliate_commissions set status = 'void' where id = p_commission and status in ('pending', 'approved');
  if not found then raise exception 'commission not found or already paid'; end if;
end $$;

-- ===== When an order is done: coins for both sides (rules set by the Master) =====
create function app.on_order_done() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'done' and old.status is distinct from 'done' then
    perform app.award(new.customer_id, 'order_done', 'customer');
    perform app.award(new.vendor_id, 'order_done', 'vendor');
  end if;
  return new;
end $$;
create trigger orders_done_rewards after update of status on orders for each row execute function app.on_order_done();

-- ===== Numbers for the dashboards =====
-- Master passes null (all franchises) or one franchise id; franchise staff must pass their own.
create function public.franchise_stats(p_franchise uuid)
returns table (vendors_total integer, vendors_pending integer, vendors_approved integer, vendors_online integer, customers integer,
               orders_30d integer, orders_done_30d integer, gross_done_30d_minor bigint)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (app.is_master() or (p_franchise is not null and app.is_staff_of(p_franchise))) then raise exception 'not allowed'; end if;
  return query select
    (select count(*)::integer from vendors v where p_franchise is null or v.franchise_id = p_franchise),
    (select count(*)::integer from vendors v where v.approval_status = 'pending' and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.approved and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.online and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select coalesce(sum(o.locked_price_minor + o.approved_extras_minor), 0)::bigint from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise));
end $$;

revoke all on function public.set_user_role(uuid, app.user_role, uuid) from public, anon;
revoke all on function public.apply_affiliate() from public, anon;
revoke all on function public.approve_affiliate(uuid, integer) from public, anon;
revoke all on function public.use_referral_code(text) from public, anon;
revoke all on function public.record_commission(uuid, integer, text) from public, anon;
revoke all on function public.approve_commissions(uuid) from public, anon;
revoke all on function public.mark_commissions_paid(uuid) from public, anon;
revoke all on function public.void_commission(uuid) from public, anon;
revoke all on function public.franchise_stats(uuid) from public, anon;
grant execute on function public.set_user_role(uuid, app.user_role, uuid) to authenticated;
grant execute on function public.apply_affiliate() to authenticated;
grant execute on function public.approve_affiliate(uuid, integer) to authenticated;
grant execute on function public.use_referral_code(text) to authenticated;
grant execute on function public.record_commission(uuid, integer, text) to authenticated;
grant execute on function public.approve_commissions(uuid) to authenticated;
grant execute on function public.mark_commissions_paid(uuid) to authenticated;
grant execute on function public.void_commission(uuid) to authenticated;
grant execute on function public.franchise_stats(uuid) to authenticated;

-- ===== 0008_push_tokens.sql =====
-- 0008: device push tokens (Expo push). One row per device token; a token belongs to whoever signed in last on that device.
-- Apps never insert directly: they call register_push_token / unregister_push_token. Sending happens server-side (Edge Function, service key kept off the apps).
create table device_push_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  token text not null unique,
  platform text not null check (platform in ('ios', 'android')),
  app text not null check (app in ('customer', 'vendor')),
  created_at timestamptz not null default now(),
  last_seen_at timestamptz not null default now()
);
create index device_push_tokens_user on device_push_tokens (user_id);
alter table device_push_tokens enable row level security;
create policy push_tokens_own_read on device_push_tokens for select to authenticated using (user_id = auth.uid());
grant select on device_push_tokens to authenticated;

create function public.register_push_token(p_token text, p_platform text, p_app text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_token is null or p_token !~ '^(Expo|Exponent)PushToken\[.+\]$' then raise exception 'not an Expo push token'; end if;
  insert into device_push_tokens (user_id, token, platform, app) values (auth.uid(), p_token, p_platform, p_app)
  on conflict (token) do update set user_id = auth.uid(), platform = excluded.platform, app = excluded.app, last_seen_at = now();
end $$;

create function public.unregister_push_token(p_token text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from device_push_tokens where token = p_token and user_id = auth.uid();
end $$;

revoke all on function public.register_push_token(text, text, text) from public;
revoke all on function public.unregister_push_token(text) from public;
grant execute on function public.register_push_token(text, text, text) to authenticated;
grant execute on function public.unregister_push_token(text) to authenticated;

-- ===== 0009_push_outbox.sql =====
-- 0009: push notification queue. Database triggers write one row per notification into push_outbox (only for people who have a
-- registered device); a database webhook on that table calls the send-push Edge Function, which sends it and removes dead tokens.
-- The webhook (and its secret) is set up per project, never in this file. The apps cannot read or write this table.
-- Texts are plain and short on purpose: no chat message text, no prices and no locations ever leave the database in a notification.
create table push_outbox (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  title text not null,
  body text not null default '',
  data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table push_outbox enable row level security; -- no policies: nobody signed in can read it
revoke all on push_outbox from anon, authenticated;

create function app.queue_push(p_user uuid, p_title text, p_body text, p_data jsonb) returns void
language sql security definer set search_path = public as $$
  insert into push_outbox (user_id, title, body, data)
  select p_user, p_title, p_body, p_data
  where exists (select 1 from device_push_tokens where user_id = p_user)
$$;
revoke all on function app.queue_push(uuid, text, text, jsonb) from public;

-- New order: tell the provider.
create function app.push_on_order_insert() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'requested' then
    perform app.queue_push(new.vendor_id, 'New order request', 'A customer booked you. Open the app to accept.', jsonb_build_object('orderId', new.id));
  elsif new.status = 'accepted' then
    perform app.queue_push(new.vendor_id, 'Your offer was chosen', 'Open the app to start the job.', jsonb_build_object('orderId', new.id));
  end if;
  return null;
end $$;
create trigger orders_push_insert after insert on orders for each row execute function app.push_on_order_insert();

-- Status changes: tell the customer how the job is going; on cancel tell the other side (both when the caller is unknown).
create function app.push_on_order_status() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.status is not distinct from old.status then return null; end if;
  if new.status = 'accepted' then perform app.queue_push(new.customer_id, 'Order accepted', 'Your provider accepted your order.', d);
  elsif new.status = 'on_the_way' then perform app.queue_push(new.customer_id, 'Your provider is on the way', 'Open the app to follow the arrival.', d);
  elsif new.status = 'arrived' then perform app.queue_push(new.customer_id, 'Your provider has arrived', '', d);
  elsif new.status = 'done' then perform app.queue_push(new.customer_id, 'Work is done', 'Open the app to see the proof photos.', d);
  elsif new.status = 'cancelled' then
    if auth.uid() is distinct from new.customer_id then perform app.queue_push(new.customer_id, 'Order cancelled', '', d); end if;
    if auth.uid() is distinct from new.vendor_id then perform app.queue_push(new.vendor_id, 'Order cancelled', '', d); end if;
  end if;
  return null;
end $$;
create trigger orders_push_status after update of status on orders for each row execute function app.push_on_order_status();

-- New chat message: tell the other members. The message text is not included.
create function app.push_on_message() returns trigger language plpgsql security definer set search_path = public as $$
declare m uuid; oid uuid;
begin
  select order_id into oid from conversations where id = new.conversation_id;
  for m in select user_id from conversation_members where conversation_id = new.conversation_id and user_id <> new.sender_id loop
    perform app.queue_push(m, 'New message', '', jsonb_build_object('conversationId', new.conversation_id, 'orderId', oid));
  end loop;
  return null;
end $$;
create trigger messages_push after insert on messages for each row execute function app.push_on_message();

-- New offer on a request: tell the customer (no price in the notification).
create function app.push_on_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare cust uuid;
begin
  select customer_id into cust from service_requests where id = new.request_id;
  if cust is not null then perform app.queue_push(cust, 'New offer', 'A provider sent you a price. Open the app to compare.', jsonb_build_object('requestId', new.request_id)); end if;
  return null;
end $$;
create trigger request_offers_push after insert on request_offers for each row execute function app.push_on_offer();

-- ===== 0010_fix_search_paths.sql =====
-- 0010: pin search_path on the functions the Supabase security advisor flagged (function_search_path_mutable), and take the anonymous role
-- off the two push-token functions (they already refuse anonymous callers, now the door is closed as well).
-- Written to run on any database: a function that does not exist there (the PostGIS ones in 0002 are not in the in-process test database) is skipped.
do $$
declare f text;
begin
  foreach f in array array[
    'app.enforce_order_rules()', 'app.enforce_vendor_rules()', 'app.guard_proof_count()', 'app.check_message_image()', 'app.touch_online()',
    'app.distance_m(double precision, double precision, double precision, double precision)', 'app.is_uuid_text(text)', 'app.request_radius_m(timestamptz)',
    'public.nearby_vendors(double precision, double precision, integer, uuid[])', 'public.category_counts(double precision, double precision, integer)'
  ] loop
    if to_regprocedure(f) is not null then execute format('alter function %s set search_path = public', f); end if;
  end loop;
end $$;

revoke execute on function public.register_push_token(text, text, text) from anon;
revoke execute on function public.unregister_push_token(text) from anon;

-- ===== 0011_push_language.sql =====
-- 0011: notification language. Each phone saves its language (en or th) when it registers; every queued notification carries English and Thai text and
-- the send-push function picks the one that matches each phone. Same rule as 0009: no chat text, prices or locations in any notification.
alter table device_push_tokens add column locale text not null default 'en' check (locale in ('en', 'th'));
alter table push_outbox add column title_th text, add column body_th text;

-- The old 3-argument function is replaced (not overloaded) so the app's call is never ambiguous.
drop function public.register_push_token(text, text, text);
create function public.register_push_token(p_token text, p_platform text, p_app text, p_locale text default 'en') returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_token is null or p_token !~ '^(Expo|Exponent)PushToken\[.+\]$' then raise exception 'not an Expo push token'; end if;
  insert into device_push_tokens (user_id, token, platform, app, locale)
  values (auth.uid(), p_token, p_platform, p_app, case when p_locale = 'th' then 'th' else 'en' end)
  on conflict (token) do update set user_id = auth.uid(), platform = excluded.platform, app = excluded.app, locale = excluded.locale, last_seen_at = now();
end $$;
revoke all on function public.register_push_token(text, text, text, text) from public, anon;
grant execute on function public.register_push_token(text, text, text, text) to authenticated;

-- Queue one notification with both languages.
drop function app.queue_push(uuid, text, text, jsonb);
create function app.queue_push(p_user uuid, p_title text, p_body text, p_title_th text, p_body_th text, p_data jsonb) returns void
language sql security definer set search_path = public as $$
  insert into push_outbox (user_id, title, body, title_th, body_th, data)
  select p_user, p_title, p_body, p_title_th, p_body_th, p_data
  where exists (select 1 from device_push_tokens where user_id = p_user)
$$;
revoke all on function app.queue_push(uuid, text, text, text, text, jsonb) from public, anon, authenticated;

create or replace function app.push_on_order_insert() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'requested' then
    perform app.queue_push(new.vendor_id, 'New order request', 'A customer booked you. Open the app to accept.', 'มีคำสั่งจองใหม่', 'ลูกค้าจองคุณ เปิดแอปเพื่อรับงาน', jsonb_build_object('orderId', new.id));
  elsif new.status = 'accepted' then
    perform app.queue_push(new.vendor_id, 'Your offer was chosen', 'Open the app to start the job.', 'ลูกค้าเลือกข้อเสนอของคุณ', 'เปิดแอปเพื่อเริ่มงาน', jsonb_build_object('orderId', new.id));
  end if;
  return null;
end $$;

create or replace function app.push_on_order_status() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.status is not distinct from old.status then return null; end if;
  if new.status = 'accepted' then perform app.queue_push(new.customer_id, 'Order accepted', 'Your provider accepted your order.', 'ผู้ให้บริการรับคำสั่งแล้ว', 'ผู้ให้บริการของคุณรับคำสั่งซื้อแล้ว', d);
  elsif new.status = 'on_the_way' then perform app.queue_push(new.customer_id, 'Your provider is on the way', 'Open the app to follow the arrival.', 'ผู้ให้บริการกำลังเดินทางมา', 'เปิดแอปเพื่อติดตามการเดินทาง', d);
  elsif new.status = 'arrived' then perform app.queue_push(new.customer_id, 'Your provider has arrived', '', 'ผู้ให้บริการมาถึงแล้ว', '', d);
  elsif new.status = 'done' then perform app.queue_push(new.customer_id, 'Work is done', 'Open the app to see the proof photos.', 'งานเสร็จแล้ว', 'เปิดแอปเพื่อดูรูปหลักฐาน', d);
  elsif new.status = 'cancelled' then
    if auth.uid() is distinct from new.customer_id then perform app.queue_push(new.customer_id, 'Order cancelled', '', 'คำสั่งถูกยกเลิก', '', d); end if;
    if auth.uid() is distinct from new.vendor_id then perform app.queue_push(new.vendor_id, 'Order cancelled', '', 'คำสั่งถูกยกเลิก', '', d); end if;
  end if;
  return null;
end $$;

create or replace function app.push_on_message() returns trigger language plpgsql security definer set search_path = public as $$
declare m uuid; oid uuid;
begin
  select order_id into oid from conversations where id = new.conversation_id;
  for m in select user_id from conversation_members where conversation_id = new.conversation_id and user_id <> new.sender_id loop
    perform app.queue_push(m, 'New message', '', 'ข้อความใหม่', '', jsonb_build_object('conversationId', new.conversation_id, 'orderId', oid));
  end loop;
  return null;
end $$;

create or replace function app.push_on_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare cust uuid;
begin
  select customer_id into cust from service_requests where id = new.request_id;
  if cust is not null then perform app.queue_push(cust, 'New offer', 'A provider sent you a price. Open the app to compare.', 'มีข้อเสนอใหม่', 'ผู้ให้บริการส่งราคามาให้ เปิดแอปเพื่อเปรียบเทียบ', jsonb_build_object('requestId', new.request_id)); end if;
  return null;
end $$;
