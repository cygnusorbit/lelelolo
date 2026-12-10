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
