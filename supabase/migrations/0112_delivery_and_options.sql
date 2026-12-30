-- Delivery fee, Minimum order and Options (MASTER_PLAN "Vendors of every kind"; design approved by the user 2026-12-30).
-- Delivery fee: Fixed fee, or By distance (a starting price plus a price for each km). Optional: Free delivery over, Delivery distance limit, Minimum order.
-- The vendor sets it; the franchise may set it for one vendor or all, and may switch off "Vendor may change delivery fee"; the Master can always override.
-- The server works the fee out. It is part of the locked price and is also kept on its own line (orders.delivery_fee_minor). Coupons do not lower it.
-- Pickup and "Vendor comes to me" have no delivery fee and no Minimum order.
-- By distance: the straight line from the shop to the customer; every km that is started counts as a whole km.
-- Options: groups of choices on an item (pick one, or pick several), each choice with its own extra price, priced on the server.

-- ===== Settings =====
create table shop_delivery (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  currency char(3) not null,                                     -- the currency the amounts were typed in; another one than the shop's = must be typed again
  mode text not null default 'fixed' check (mode in ('fixed', 'distance')),
  fee_minor integer not null default 0 check (fee_minor between 0 and 100000000),              -- the Fixed fee, or the starting price
  per_km_minor integer not null default 0 check (per_km_minor between 0 and 100000000),
  free_over_minor integer check (free_over_minor between 1 and 1000000000),
  limit_m integer check (limit_m between 100 and 200000),
  min_order_minor integer not null default 0 check (min_order_minor between 0 and 1000000000),
  updated_at timestamptz not null default now()
);
-- What a franchise set for all its shops, one row per currency. New shops and shops that change to that currency take it over.
create table franchise_delivery (
  franchise_id uuid not null references franchises(id) on delete cascade,
  currency char(3) not null,
  mode text not null check (mode in ('fixed', 'distance')),
  fee_minor integer not null, per_km_minor integer not null, free_over_minor integer, limit_m integer, min_order_minor integer not null,
  updated_at timestamptz not null default now(),
  primary key (franchise_id, currency)
);
alter table franchises add column vendors_may_change_delivery boolean not null default true;
alter table shop_delivery enable row level security;
alter table franchise_delivery enable row level security;
create policy shop_delivery_read on shop_delivery for select to authenticated
  using (vendor_id = auth.uid() or app.is_master() or exists (select 1 from vendors v where v.id = vendor_id and app.is_staff_of(v.franchise_id)));
create policy franchise_delivery_read on franchise_delivery for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
grant select on shop_delivery, franchise_delivery to authenticated;
revoke insert, update, delete on shop_delivery, franchise_delivery from anon, authenticated;

create function app.amount_of(p jsonb, k text) returns integer language plpgsql immutable set search_path = public as $$
begin
  if coalesce(p->>k, '') = '' then return null; end if;
  if (p->>k) !~ '^[0-9]{1,9}$' then raise exception 'invalid delivery amount'; end if;
  return (p->>k)::integer;
end $$;

-- p: mode, feeMinor, perKmMinor, freeOverMinor, limitM, minOrderMinor, currency (the one the amounts were typed in).
create function app.write_delivery(v vendors, p jsonb) returns void language plpgsql security definer set search_path = public as $$
begin
  if coalesce(p->>'mode', '') not in ('fixed', 'distance') then raise exception 'choose Fixed fee or By distance'; end if;
  if coalesce(p->>'currency', '') <> v.currency then raise exception 'enter the price in the shop currency'; end if;
  if p->>'mode' = 'distance' and (v.lat is null or v.lng is null) then raise exception 'set the shop location first'; end if;
  insert into shop_delivery (vendor_id, currency, mode, fee_minor, per_km_minor, free_over_minor, limit_m, min_order_minor)
  values (v.id, v.currency, p->>'mode', coalesce(app.amount_of(p, 'feeMinor'), 0), case when p->>'mode' = 'distance' then coalesce(app.amount_of(p, 'perKmMinor'), 0) else 0 end,
          nullif(app.amount_of(p, 'freeOverMinor'), 0), nullif(app.amount_of(p, 'limitM'), 0), coalesce(app.amount_of(p, 'minOrderMinor'), 0))
  on conflict (vendor_id) do update set currency = excluded.currency, mode = excluded.mode, fee_minor = excluded.fee_minor, per_km_minor = excluded.per_km_minor,
    free_over_minor = excluded.free_over_minor, limit_m = excluded.limit_m, min_order_minor = excluded.min_order_minor, updated_at = now();
end $$;
revoke all on function app.amount_of(jsonb, text), app.write_delivery(vendors, jsonb) from public, anon, authenticated;

create function public.set_shop_delivery(p_delivery jsonb, p_vendor uuid default null) returns void language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; lvl text; was jsonb;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = coalesce(p_vendor, auth.uid()) for update;
  lvl := case when v.id is not null then app.shop_level(v) end;
  if lvl is null then raise exception 'not allowed'; end if;
  if lvl = 'vendor' and not (select f.vendors_may_change_delivery from franchises f where f.id = v.franchise_id) then raise exception 'your franchise sets this'; end if;
  select to_jsonb(d) - 'vendor_id' - 'updated_at' into was from shop_delivery d where d.vendor_id = v.id;
  perform app.write_delivery(v, p_delivery);
  insert into shop_changes (franchise_id, vendor_id, changed_by, level, what, before, after)
  select v.franchise_id, v.id, auth.uid(), lvl, 'delivery', was, to_jsonb(d) - 'vendor_id' - 'updated_at' from shop_delivery d where d.vendor_id = v.id;
  if lvl <> 'vendor' then perform app.queue_message(v.id, 'shop.delivery_changed'); end if;
end $$;

-- One Delivery fee for every shop of the franchise that uses this currency (and for its new shops). Returns how many shops were changed.
create function public.set_franchise_delivery(p_franchise uuid, p_delivery jsonb) returns integer language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; n integer := 0; cur text := coalesce(p_delivery->>'currency', '');
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  if not app.currency_offered(p_franchise, cur) then raise exception 'this currency is not offered here'; end if;
  if coalesce(p_delivery->>'mode', '') not in ('fixed', 'distance') then raise exception 'choose Fixed fee or By distance'; end if;
  insert into franchise_delivery (franchise_id, currency, mode, fee_minor, per_km_minor, free_over_minor, limit_m, min_order_minor)
  values (p_franchise, cur, p_delivery->>'mode', coalesce(app.amount_of(p_delivery, 'feeMinor'), 0), case when p_delivery->>'mode' = 'distance' then coalesce(app.amount_of(p_delivery, 'perKmMinor'), 0) else 0 end,
          nullif(app.amount_of(p_delivery, 'freeOverMinor'), 0), nullif(app.amount_of(p_delivery, 'limitM'), 0), coalesce(app.amount_of(p_delivery, 'minOrderMinor'), 0))
  on conflict (franchise_id, currency) do update set mode = excluded.mode, fee_minor = excluded.fee_minor, per_km_minor = excluded.per_km_minor,
    free_over_minor = excluded.free_over_minor, limit_m = excluded.limit_m, min_order_minor = excluded.min_order_minor, updated_at = now();
  for v in select * from vendors where franchise_id = p_franchise and currency = cur and (p_delivery->>'mode' = 'fixed' or lat is not null) loop
    perform public.set_shop_delivery(p_delivery, v.id);
    n := n + 1;
  end loop;
  return n;
end $$;

create function public.set_vendors_may_change_delivery(p_franchise uuid, p_may boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  update franchises set vendors_may_change_delivery = coalesce(p_may, true) where id = p_franchise;
  if not found then raise exception 'franchise not found'; end if;
end $$;

create function public.my_shop_delivery() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('currency', v.currency, 'may_change', f.vendors_may_change_delivery, 'has_location', v.lat is not null and v.lng is not null,
    'delivery', (select to_jsonb(d) - 'vendor_id' - 'updated_at' from shop_delivery d where d.vendor_id = v.id))
  from vendors v join franchises f on f.id = v.franchise_id where v.id = auth.uid()
$$;
revoke all on function public.set_shop_delivery(jsonb, uuid), public.set_franchise_delivery(uuid, jsonb), public.set_vendors_may_change_delivery(uuid, boolean), public.my_shop_delivery() from public, anon;
grant execute on function public.set_shop_delivery(jsonb, uuid), public.set_franchise_delivery(uuid, jsonb), public.set_vendors_may_change_delivery(uuid, boolean), public.my_shop_delivery() to authenticated;

-- A new shop, or one that changed its currency or franchise, takes what the franchise set for that currency. Without that, a new shop delivers for free
-- until the vendor sets a fee, and a shop whose currency changed offers no delivery until the fee is typed again.
create function app.shop_delivery_default() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into shop_delivery (vendor_id, currency, mode, fee_minor, per_km_minor, free_over_minor, limit_m, min_order_minor)
  select new.id, d.currency, d.mode, d.fee_minor, d.per_km_minor, d.free_over_minor, d.limit_m, d.min_order_minor
  from franchise_delivery d where d.franchise_id = new.franchise_id and d.currency = new.currency
  on conflict (vendor_id) do update set currency = excluded.currency, mode = excluded.mode, fee_minor = excluded.fee_minor, per_km_minor = excluded.per_km_minor,
    free_over_minor = excluded.free_over_minor, limit_m = excluded.limit_m, min_order_minor = excluded.min_order_minor, updated_at = now();
  return new;
end $$;
revoke all on function app.shop_delivery_default() from public, anon, authenticated;
create trigger vendors_zz_delivery_new after insert on vendors for each row execute function app.shop_delivery_default();
create trigger vendors_zz_delivery_changed after update on vendors for each row when (old.currency is distinct from new.currency or old.franchise_id is distinct from new.franchise_id) execute function app.shop_delivery_default();

insert into message_templates (key, title_en, body_en) values
  ('shop.delivery_changed', 'Your delivery fee was changed', 'Your franchise changed it. Open Delivery fee to see it.');
insert into message_template_texts (key, language_code, title, body, source) values
  ('shop.delivery_changed', 'th', 'ค่าจัดส่งของคุณถูกเปลี่ยน', 'แฟรนไชส์ของคุณเป็นผู้เปลี่ยน เปิดหน้าค่าจัดส่งเพื่อดู', 'typed');

-- ===== The fee for one order =====
-- p_total: the items before any coupon. status: ok, share_location (By distance or a limit, and the place is unknown), too_far, below_minimum, unavailable.
create function app.delivery_quote(v vendors, p_total bigint, p_lat double precision, p_lng double precision) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare d shop_delivery%rowtype; far double precision; fee bigint; st text := 'ok';
begin
  select * into d from shop_delivery where vendor_id = v.id;
  if d.vendor_id is null then return jsonb_build_object('status', 'ok', 'currency', v.currency, 'fee_minor', 0, 'min_order_minor', 0); end if;
  if d.currency <> v.currency or (d.mode = 'distance' and v.lat is null) then return jsonb_build_object('status', 'unavailable', 'currency', v.currency); end if;
  if p_lat is not null and p_lng is not null and v.lat is not null then far := app.distance_m(v.lat, v.lng, p_lat, p_lng); end if;
  if d.mode = 'fixed' then fee := d.fee_minor;
  elsif far is not null then fee := d.fee_minor + d.per_km_minor::bigint * ceil(far / 1000)::bigint;
  end if;
  if d.free_over_minor is not null and p_total >= d.free_over_minor then fee := 0; end if;
  if far is null and (fee is null or (d.limit_m is not null and v.lat is not null)) then st := 'share_location';
  elsif d.limit_m is not null and far > d.limit_m then st := 'too_far';
  elsif p_total < d.min_order_minor then st := 'below_minimum';
  end if;
  return jsonb_build_object('status', st, 'currency', v.currency, 'mode', d.mode, 'fee_minor', fee, 'base_minor', d.fee_minor, 'per_km_minor', d.per_km_minor,
    'free_over_minor', d.free_over_minor, 'limit_m', d.limit_m, 'min_order_minor', d.min_order_minor, 'distance_m', round(far));
end $$;
revoke all on function app.delivery_quote(vendors, bigint, double precision, double precision) from public, anon, authenticated;

create function public.delivery_quote(p_vendor uuid, p_total bigint, p_lat double precision default null, p_lng double precision default null) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then raise exception 'this provider is not available'; end if;
  return app.delivery_quote(v, greatest(coalesce(p_total, 0), 0), p_lat, p_lng);
end $$;
revoke all on function public.delivery_quote(uuid, bigint, double precision, double precision) from public;
grant execute on function public.delivery_quote(uuid, bigint, double precision, double precision) to anon, authenticated;

alter table orders add column delivery_fee_minor integer not null default 0 check (delivery_fee_minor >= 0);  -- already inside locked_price_minor
-- Same as 0111, plus: the delivery fee is as locked as the price.
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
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
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency or new.delivery_fee_minor is distinct from old.delivery_fee_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- ===== Options =====
create table offer_option_groups (
  id uuid primary key default gen_random_uuid(),
  offer_id uuid not null references offers(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 60),
  pick text not null check (pick in ('one', 'several')),   -- one: the customer must pick exactly one; several: none, one or more
  sort integer not null default 0
);
create index offer_option_groups_offer_idx on offer_option_groups (offer_id);
create table offer_option_choices (
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references offer_option_groups(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 60),
  extra_minor integer not null default 0 check (extra_minor between 0 and 100000000),  -- in the currency of the item
  available boolean not null default true,
  sort integer not null default 0
);
create index offer_option_choices_group_idx on offer_option_choices (group_id);
alter table offer_option_groups enable row level security;
alter table offer_option_choices enable row level security;
-- Whoever can see the item can see its options.
create policy option_groups_read on offer_option_groups for select to anon, authenticated using (exists (select 1 from offers o where o.id = offer_id));
create policy option_choices_read on offer_option_choices for select to anon, authenticated using (exists (select 1 from offer_option_groups g where g.id = group_id));
grant select on offer_option_groups, offer_option_choices to anon, authenticated;
revoke insert, update, delete on offer_option_groups, offer_option_choices from anon, authenticated;
alter table order_items add column choices jsonb not null default '[]'::jsonb;  -- what was picked, as it was that day: [{"title": "Large", "extra_minor": 2000}]

-- Replaces the options of an item. p: [{"title", "pick", "choices": [{"title", "extraMinor", "available"}]}]
create function app.write_options(p_offer uuid, p jsonb) returns void language plpgsql security definer set search_path = public as $$
declare g jsonb; c jsonb; gid uuid; gi integer := 0; ci integer;
begin
  if jsonb_typeof(p) <> 'array' or jsonb_array_length(p) > 10 then raise exception 'at most 10 option groups'; end if;
  delete from offer_option_groups where offer_id = p_offer;
  for g in select * from jsonb_array_elements(p) loop
    if char_length(btrim(coalesce(g->>'title', ''))) not between 1 and 60 then raise exception 'every option group needs a name'; end if;
    if coalesce(g->>'pick', '') not in ('one', 'several') then raise exception 'choose Pick one or Pick several'; end if;
    if jsonb_typeof(g->'choices') is distinct from 'array' or jsonb_array_length(g->'choices') not between 1 and 30 then raise exception 'an option group needs 1 to 30 choices'; end if;
    insert into offer_option_groups (offer_id, title, pick, sort) values (p_offer, btrim(g->>'title'), g->>'pick', gi) returning id into gid;
    gi := gi + 1; ci := 0;
    for c in select * from jsonb_array_elements(g->'choices') loop
      if char_length(btrim(coalesce(c->>'title', ''))) not between 1 and 60 then raise exception 'every choice needs a name'; end if;
      if coalesce(c->>'extraMinor', '0') !~ '^[0-9]{1,8}$' then raise exception 'invalid price'; end if;
      insert into offer_option_choices (group_id, title, extra_minor, available, sort) values (gid, btrim(c->>'title'), coalesce(c->>'extraMinor', '0')::integer, coalesce((c->>'available')::boolean, true), ci);
      ci := ci + 1;
    end loop;
    if g->>'pick' = 'one' and not exists (select 1 from offer_option_choices where group_id = gid and available) then raise exception 'a Pick one group needs a choice that is available'; end if;
  end loop;
end $$;
revoke all on function app.write_options(uuid, jsonb) from public, anon, authenticated;

-- Checks what a customer picked for one item and returns it with its prices. Every "one" group must have exactly one choice.
create function app.read_choices(p_offer uuid, p_choices jsonb) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare ids uuid[]; r jsonb;
begin
  if p_choices is null or jsonb_typeof(p_choices) = 'null' then p_choices := '[]'::jsonb; end if;
  if jsonb_typeof(p_choices) <> 'array' or jsonb_array_length(p_choices) > 100 then raise exception 'these options cannot be ordered'; end if;
  select coalesce(array_agg(x::uuid), '{}') into ids from jsonb_array_elements_text(p_choices) x;
  select coalesce(jsonb_agg(jsonb_build_object('title', c.title, 'extra_minor', c.extra_minor) order by g.sort, c.sort), '[]'::jsonb) into r
  from offer_option_choices c join offer_option_groups g on g.id = c.group_id where g.offer_id = p_offer and c.available and c.id = any(ids);
  if jsonb_array_length(r) <> cardinality(ids) then raise exception 'these options cannot be ordered'; end if;  -- unknown, of another item, sold out or twice
  if exists (select 1 from offer_option_groups g where g.offer_id = p_offer and g.pick = 'one' and (select count(*) from offer_option_choices c where c.group_id = g.id and c.id = any(ids)) <> 1) then
    raise exception 'pick one of each option';
  end if;
  return r;
end $$;
revoke all on function app.read_choices(uuid, jsonb) from public, anon, authenticated;

-- Same as 0111, plus the options of the item.
create or replace function app.write_offer(v vendors, o jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare
  oid uuid := nullif(o->>'id', '')::uuid;
  old offers%rowtype;
  kind text;
  cur text := nullif(o->>'currency', '');
  pays app.payment_method[];
  dur integer; disc integer; disc_end date; st integer;
begin
  if v.category_id is null then raise exception 'choose a category first'; end if;
  if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
  if coalesce(o->>'priceMinor', '') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
  select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
  if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
  if coalesce(o->>'discountPriceMinor', '') <> '' and (o->>'discountPriceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid discount price'; end if;
  disc := nullif(o->>'discountPriceMinor', '')::integer;
  if disc is not null and disc >= (o->>'priceMinor')::integer then raise exception 'the discount price must be below the normal price'; end if;
  if coalesce(o->>'discountEndsOn', '') <> '' then
    if disc is null then raise exception 'a discount end date needs a discount price'; end if;
    if (o->>'discountEndsOn') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then raise exception 'invalid discount end date'; end if;
    disc_end := (o->>'discountEndsOn')::date;
  end if;
  if coalesce(o->>'stock', '') <> '' and (o->>'stock') !~ '^[0-9]{1,9}$' then raise exception 'stock cannot be negative'; end if;
  st := nullif(o->>'stock', '')::integer;

  if oid is not null then
    select * into old from offers where id = oid and vendor_id = v.id and removed_at is null for update;
    if not found then raise exception 'unknown offer'; end if;
  end if;
  -- The app says which currency the price was typed in. After a change of the shop currency an old price must be typed again, never reused.
  if coalesce(cur, old.currency, v.currency) <> v.currency then raise exception 'enter the price in the shop currency'; end if;
  if not (o ? 'options') and old.id is not null and old.currency <> v.currency and exists (
    select 1 from offer_option_choices c join offer_option_groups g on g.id = c.group_id where g.offer_id = old.id and c.extra_minor > 0) then
    raise exception 'enter the price in the shop currency';  -- the extra prices of its options are in the old currency too
  end if;
  kind := coalesce(nullif(o->>'type', ''), old.type::text, 'service');
  if kind not in ('service', 'product') then raise exception 'unknown item type'; end if;
  dur := case when kind = 'product' then null else nullif(o->>'durationMinutes', '')::integer end;

  if oid is not null then
    update offers set type = kind::app.offer_type, title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
      discount_price_minor = disc, discount_ends_on = disc_end,
      price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
      service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
      active = coalesce((o->>'active')::boolean, true), category_id = v.category_id, currency = v.currency,
      -- Orders lower the stock, so it changes here only when the vendor typed a new number (the key is sent).
      stock = case when o ? 'stock' then st else stock end
    where id = oid;
  else
    if (select count(*) from offers where vendor_id = v.id and removed_at is null) >= 200 then raise exception 'too many offers'; end if;
    insert into offers (franchise_id, vendor_id, category_id, type, title, price_minor, discount_price_minor, discount_ends_on, price_is_from,
                        duration_minutes, service_location, payment_methods, active, stock)
    values (v.franchise_id, v.id, v.category_id, kind::app.offer_type, btrim(o->>'title'), (o->>'priceMinor')::integer, disc, disc_end,
            coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
            coalesce((o->>'active')::boolean, true), st)
    returning id into oid;
  end if;
  if o ? 'options' then perform app.write_options(oid, o->'options'); end if;  -- not sent = unchanged
  return oid;
end $$;

-- Same as 0110, plus the delivery fee, the minimum order and the options.
drop function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text);
create function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null,
  p_fulfilment app.fulfilment default 'at_my_place', p_coupon text default null,
  p_delivery_fee integer default null  -- the fee the customer saw; the order is refused when it is no longer that
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype; cp vendor_coupons%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0; discount integer := 0;
  picked jsonb; extras integer; quote jsonb; fee integer := 0;
  ends timestamptz; new_id uuid; conv uuid;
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
  if p_fulfilment = 'pickup' and coalesce(btrim(v.address), '') = '' then raise exception 'pickup is not available at this shop'; end if;

  for item in select * from jsonb_array_elements(p_items) loop
    qty := (item->>'quantity')::integer;
    if qty is null or qty < 1 or qty > 99 then raise exception 'invalid quantity'; end if;
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active for update;
    if off.id is null then raise exception 'service not found'; end if;
    if not off.available then raise exception 'this item is not available today'; end if;
    if off.stock is not null then
      if off.stock < qty then raise exception 'not enough stock'; end if;
      update offers set stock = stock - qty where id = off.id;
    end if;
    picked := app.read_choices(off.id, item->'choices');
    select coalesce(sum((x->>'extra_minor')::integer), 0) into extras from jsonb_array_elements(picked) x;
    total := total + (app.effective_price(off) + extras) * qty;
    -- Only services use the vendor's time; a product has no duration.
    if off.type <> 'product' then minutes := minutes + coalesce(off.duration_minutes, 60) * qty; end if;
  end loop;

  -- Free delivery over and Minimum order look at the items before a coupon, and a coupon never lowers the fee.
  if p_fulfilment = 'delivery' then
    quote := app.delivery_quote(v, total, p_lat, p_lng);
    case quote->>'status'
      when 'ok' then fee := (quote->>'fee_minor')::integer;
      when 'share_location' then raise exception 'share your location for the delivery fee';
      when 'too_far' then raise exception 'you are outside the delivery distance of this shop';
      when 'below_minimum' then raise exception 'the minimum order for delivery is not reached';
      else raise exception 'delivery is not available at this shop';
    end case;
  end if;
  if fee <> coalesce(p_delivery_fee, 0) then raise exception 'the delivery fee changed'; end if;

  if p_coupon is not null and btrim(p_coupon) <> '' then
    select * into cp from vendor_coupons where vendor_id = p_vendor and code = upper(btrim(p_coupon)) for update;
    if cp.id is null or not cp.active or (cp.expires_at is not null and cp.expires_at < now())
       or (cp.max_uses is not null and cp.used_count >= cp.max_uses) or total < cp.min_total_minor then
      raise exception 'this coupon cannot be used';
    end if;
    discount := least(total, case when cp.percent_off is not null then (total * cp.percent_off) / 100 else cp.amount_off_minor end);
    update vendor_coupons set used_count = used_count + 1 where id = cp.id;
  end if;

  if p_start is not null then
    if minutes = 0 then raise exception 'an order with only products has no time slot'; end if;
    if p_start <= now() then raise exception 'choose a time in the future'; end if;
    ends := p_start + make_interval(mins => minutes);
    if not app.slot_in_schedule(p_vendor, p_start, ends) then
      if (p_start at time zone (select timezone from franchises where id = v.franchise_id))::date <> (ends at time zone (select timezone from franchises where id = v.franchise_id))::date then
        raise exception 'a booking must finish on the same day';
      end if;
      raise exception 'the provider is not working at that time';
    end if;
  end if;

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng, fulfilment, coupon_code, discount_minor, delivery_fee_minor)
  values (v.franchise_id, caller, p_vendor, total - discount + fee, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end,
          p_fulfilment, case when discount > 0 or cp.id is not null then cp.code end, discount, fee)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    picked := app.read_choices(off.id, item->'choices');
    select coalesce(sum((x->>'extra_minor')::integer), 0) into extras from jsonb_array_elements(picked) x;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, normal_price_minor, quantity, choices)
    values (new_id, v.franchise_id, off.id, off.title, app.effective_price(off) + extras, off.price_minor + extras, (item->>'quantity')::integer, picked);
  end loop;

  if p_lat is not null then
    insert into order_private_location (order_id, lat, lng) values (new_id, p_lat, p_lng);
  end if;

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
revoke all on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text, integer) from public, anon;
grant execute on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text, integer) to authenticated;

-- Same as 0111, plus the delivery settings and the options.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id), 'currency', v.currency,
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'delivery', (select jsonb_build_object('mode', d.mode, 'fee_minor', d.fee_minor, 'per_km_minor', d.per_km_minor, 'free_over_minor', d.free_over_minor, 'limit_m', d.limit_m, 'min_order_minor', d.min_order_minor)
                 from shop_delivery d where d.vendor_id = v.id and d.currency = v.currency),
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'type', o.type, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,
                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,
                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,
                'options', coalesce((select jsonb_agg(jsonb_build_object('title', g.title, 'pick', g.pick,
                    'choices', (select coalesce(jsonb_agg(jsonb_build_object('title', c.title, 'extra_minor', c.extra_minor) order by c.sort), '[]'::jsonb) from offer_option_choices c where c.group_id = g.id and c.available)) order by g.sort)
                  from offer_option_groups g where g.offer_id = o.id), '[]'::jsonb),
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
