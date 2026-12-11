-- 0015: shop front, sections, stock, cart options (pickup / delivery), vendor coupons, favourites, public shop page data (Phase 11).
-- Follows docs/MASTER_PLAN.md Phase 11. Tested by packages/db-tests/src/shopfront.test.ts.

alter table vendors
  add column description text check (description is null or char_length(description) <= 600),
  add column address text check (address is null or char_length(address) <= 200),
  add column comes_to_you boolean not null default true;

create table shop_sections (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id) on delete cascade,
  title text not null check (char_length(btrim(title)) between 1 and 60),
  sort integer not null default 0,
  created_at timestamptz not null default now()
);
create index shop_sections_vendor_idx on shop_sections (vendor_id, sort);

alter table offers
  add column section_id uuid references shop_sections(id) on delete set null,
  add column stock integer check (stock is null or stock >= 0),         -- null = not counted
  add column available boolean not null default true;                    -- the "not today" / sold out switch

create type app.fulfilment as enum ('at_my_place', 'pickup', 'delivery');
create table vendor_coupons (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id) on delete cascade,
  code text not null check (code ~ '^[A-Z0-9]{3,16}$'),
  percent_off integer check (percent_off between 1 and 90),
  amount_off_minor integer check (amount_off_minor > 0),
  min_total_minor integer not null default 0 check (min_total_minor >= 0),
  max_uses integer check (max_uses is null or max_uses > 0),
  used_count integer not null default 0,
  expires_at timestamptz,
  active boolean not null default true,
  created_at timestamptz not null default now(),
  unique (vendor_id, code),
  check ((percent_off is null) <> (amount_off_minor is null))             -- exactly one kind of discount
);

alter table orders
  add column fulfilment app.fulfilment not null default 'at_my_place',
  add column coupon_code text,
  add column discount_minor integer not null default 0 check (discount_minor >= 0);

create table favourites (
  customer_id uuid not null references profiles(id) on delete cascade,
  vendor_id uuid not null references vendors(id) on delete cascade,
  notify boolean not null default false,
  last_notified_at timestamptz,
  created_at timestamptz not null default now(),
  primary key (customer_id, vendor_id)
);

-- The order rules gate the new order columns too.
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
  if new.locked_price_minor is distinct from old.locked_price_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- ===== Placing an order: stock, availability, pickup/delivery and a vendor coupon (replaces the 0003 function) =====
drop function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision);
create function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null,
  p_fulfilment app.fulfilment default 'at_my_place', p_coupon text default null
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype; cp vendor_coupons%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0; discount integer := 0;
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
    total := total + off.price_minor * qty;
    minutes := minutes + coalesce(off.duration_minutes, 60) * qty;
  end loop;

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
    if p_start <= now() then raise exception 'choose a time in the future'; end if;
    ends := p_start + make_interval(mins => minutes);
    if not app.slot_in_schedule(p_vendor, p_start, ends) then
      if (p_start at time zone (select timezone from franchises where id = v.franchise_id))::date <> (ends at time zone (select timezone from franchises where id = v.franchise_id))::date then
        raise exception 'a booking must finish on the same day';
      end if;
      raise exception 'the provider is not working at that time';
    end if;
  end if;

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng, fulfilment, coupon_code, discount_minor)
  values (v.franchise_id, caller, p_vendor, total - discount, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end,
          p_fulfilment, case when discount > 0 or cp.id is not null then cp.code end, discount)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, quantity)
    values (new_id, v.franchise_id, off.id, off.title, off.price_minor, (item->>'quantity')::integer);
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
revoke all on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text) from public, anon;
grant execute on function public.place_order(uuid, jsonb, timestamptz, app.payment_method, double precision, double precision, app.fulfilment, text) to authenticated;

-- A cancelled order puts its stock back and frees its coupon use.
create function app.restore_stock() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'cancelled' and old.status is distinct from 'cancelled' then
    update offers o set stock = o.stock + i.quantity from order_items i where i.order_id = new.id and i.offer_id = o.id and o.stock is not null;
    if new.coupon_code is not null then
      update vendor_coupons set used_count = greatest(used_count - 1, 0) where vendor_id = new.vendor_id and code = new.coupon_code;
    end if;
  end if;
  return new;
end $$;
create trigger orders_restore_stock after update of status on orders for each row execute function app.restore_stock();

-- ===== The vendor manages the shop front =====
create function public.update_shop_front(p_description text, p_address text, p_comes_to_you boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only vendors can change a shop'; end if;
  if char_length(coalesce(p_description, '')) > 600 then raise exception 'the description is too long'; end if;
  if char_length(coalesce(p_address, '')) > 200 then raise exception 'the address is too long'; end if;
  update vendors set description = nullif(btrim(coalesce(p_description, '')), ''), address = nullif(btrim(coalesce(p_address, '')), ''), comes_to_you = coalesce(p_comes_to_you, true) where id = auth.uid();
end $$;

create function public.save_section(p_id uuid, p_title text, p_sort integer) returns uuid
language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; sid uuid := p_id;
begin
  select * into v from vendors where id = auth.uid();
  if v.id is null then raise exception 'only vendors can change a shop'; end if;
  if btrim(coalesce(p_title, '')) = '' or char_length(p_title) > 60 then raise exception 'the section name must be 1 to 60 letters'; end if;
  if sid is null then
    if (select count(*) from shop_sections where vendor_id = v.id) >= 20 then raise exception 'too many sections'; end if;
    insert into shop_sections (franchise_id, vendor_id, title, sort) values (v.franchise_id, v.id, btrim(p_title), coalesce(p_sort, 0)) returning id into sid;
  else
    update shop_sections set title = btrim(p_title), sort = coalesce(p_sort, sort) where id = sid and vendor_id = v.id;
    if not found then raise exception 'section not found'; end if;
  end if;
  return sid;
end $$;
create function public.delete_section(p_id uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  delete from shop_sections where id = p_id and vendor_id = auth.uid();
  if not found then raise exception 'section not found'; end if;
end $$;

-- Section, stock and the "not today" switch of one offer.
create function public.set_offer_front(p_offer uuid, p_section uuid, p_stock integer, p_available boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if p_stock is not null and p_stock < 0 then raise exception 'stock cannot be negative'; end if;
  if p_section is not null and not exists (select 1 from shop_sections where id = p_section and vendor_id = auth.uid()) then raise exception 'section not found'; end if;
  update offers set section_id = p_section, stock = p_stock, available = coalesce(p_available, true) where id = p_offer and vendor_id = auth.uid();
  if not found then raise exception 'offer not found'; end if;
end $$;

create function public.save_coupon(p_id uuid, p_code text, p_percent integer, p_amount integer, p_min integer, p_max_uses integer, p_expires timestamptz, p_active boolean) returns uuid
language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; cid uuid := p_id; c text := upper(btrim(coalesce(p_code, '')));
begin
  select * into v from vendors where id = auth.uid();
  if v.id is null then raise exception 'only vendors can change a shop'; end if;
  if c !~ '^[A-Z0-9]{3,16}$' then raise exception 'the coupon code must be 3 to 16 letters or numbers'; end if;
  if (p_percent is null) = (p_amount is null) then raise exception 'choose a percentage or an amount'; end if;
  if cid is null then
    if (select count(*) from vendor_coupons where vendor_id = v.id) >= 20 then raise exception 'too many coupons'; end if;
    insert into vendor_coupons (franchise_id, vendor_id, code, percent_off, amount_off_minor, min_total_minor, max_uses, expires_at, active)
    values (v.franchise_id, v.id, c, p_percent, p_amount, coalesce(p_min, 0), p_max_uses, p_expires, coalesce(p_active, true)) returning id into cid;
  else
    update vendor_coupons set code = c, percent_off = p_percent, amount_off_minor = p_amount, min_total_minor = coalesce(p_min, 0),
      max_uses = p_max_uses, expires_at = p_expires, active = coalesce(p_active, true) where id = cid and vendor_id = v.id;
    if not found then raise exception 'coupon not found'; end if;
  end if;
  return cid;
exception when unique_violation then raise exception 'you already have a coupon with that code';
end $$;

-- ===== Favourites (customers) =====
create function public.set_favourite(p_vendor uuid, p_on boolean, p_notify boolean default false) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from vendors v join profiles me on me.id = auth.uid() where v.id = p_vendor and v.franchise_id = me.franchise_id) then raise exception 'this provider is not in your area'; end if;
  if coalesce(p_on, true) then
    insert into favourites (customer_id, vendor_id, notify) values (auth.uid(), p_vendor, coalesce(p_notify, false))
    on conflict (customer_id, vendor_id) do update set notify = coalesce(p_notify, false);
  else
    delete from favourites where customer_id = auth.uid() and vendor_id = p_vendor;
  end if;
end $$;

-- The notification kind can be named in the push data ('alerts', 'promotions'); the person's switch for that kind decides about the phone push.
create or replace function app.queue_push(p_user uuid, p_title text, p_body text, p_title_th text, p_body_th text, p_data jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare v_kind text; v_on boolean;
begin
  v_kind := case when p_data->>'kind' in ('orders', 'chat', 'alerts', 'promotions') then p_data->>'kind'
                 when p_data ? 'conversationId' then 'chat' else 'orders' end;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data) values (p_user, v_kind, p_title, p_body, p_title_th, p_body_th, p_data);
  select case v_kind when 'chat' then coalesce(p.chat, true) when 'alerts' then coalesce(p.alerts, true) when 'promotions' then coalesce(p.promotions, true) else coalesce(p.orders, true) end
    into v_on from (select 1) x left join notification_prefs p on p.user_id = p_user;
  if coalesce(v_on, true) and exists (select 1 from device_push_tokens where user_id = p_user) then
    insert into push_outbox (user_id, title, body, title_th, body_th, data) values (p_user, p_title, p_body, p_title_th, p_body_th, p_data);
  end if;
end $$;
revoke all on function app.queue_push(uuid, text, text, text, text, jsonb) from public, anon, authenticated;

-- Followers who asked for it hear when a shop opens, at most once every six hours. The text has no places or prices.
create function app.notify_favourites() returns trigger language plpgsql security definer set search_path = public as $$
declare f record;
begin
  if new.online and not old.online and new.approved and new.published then
    for f in select customer_id from favourites where vendor_id = new.id and notify and (last_notified_at is null or last_notified_at < now() - interval '6 hours') loop
      perform app.queue_push(f.customer_id, 'A shop you follow is open', new.shop_name, 'ร้านที่คุณติดตามเปิดแล้ว', new.shop_name, jsonb_build_object('kind', 'alerts', 'vendorId', new.id));
      update favourites set last_notified_at = now() where customer_id = f.customer_id and vendor_id = new.id;
    end loop;
  end if;
  return new;
end $$;
create trigger vendors_notify_favourites after update of online on vendors for each row execute function app.notify_favourites();

-- ===== Public shop page: what anyone on the web may see about an approved, published shop =====
create function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', v.description, 'address', v.address, 'comes_to_you', v.comes_to_you,
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;

-- ===== Access =====
alter table shop_sections enable row level security;
alter table vendor_coupons enable row level security;
alter table favourites enable row level security;
create policy sections_public on shop_sections for select to anon, authenticated using (exists (select 1 from vendors v where v.id = vendor_id and v.approved and v.published) or vendor_id = auth.uid());
create policy coupons_own on vendor_coupons for select to authenticated using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy favourites_own on favourites for select to authenticated using (customer_id = auth.uid());
grant select on shop_sections to anon, authenticated;
grant select on vendor_coupons, favourites to authenticated;
grant select (description, address, comes_to_you) on vendors to anon, authenticated;
grant select (section_id, stock, available) on offers to anon, authenticated;

revoke all on function public.update_shop_front(text, text, boolean) from public, anon;
revoke all on function public.save_section(uuid, text, integer) from public, anon;
revoke all on function public.delete_section(uuid) from public, anon;
revoke all on function public.set_offer_front(uuid, uuid, integer, boolean) from public, anon;
revoke all on function public.save_coupon(uuid, text, integer, integer, integer, integer, timestamptz, boolean) from public, anon;
revoke all on function public.set_favourite(uuid, boolean, boolean) from public, anon;
grant execute on function public.update_shop_front(text, text, boolean) to authenticated;
grant execute on function public.save_section(uuid, text, integer) to authenticated;
grant execute on function public.delete_section(uuid) to authenticated;
grant execute on function public.set_offer_front(uuid, uuid, integer, boolean) to authenticated;
grant execute on function public.save_coupon(uuid, text, integer, integer, integer, integer, timestamptz, boolean) to authenticated;
grant execute on function public.set_favourite(uuid, boolean, boolean) to authenticated;
grant execute on function public.public_shop(uuid) to anon, authenticated;
