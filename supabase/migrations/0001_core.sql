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
