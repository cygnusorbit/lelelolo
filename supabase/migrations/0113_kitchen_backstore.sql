-- 0113: Kitchen / BackStore with Manual. Plan: section 7, "Vendors of every kind, control levels and Kitchen / BackStore".
-- One tablet app: "Kitchen" for restaurants, "BackStore" for shops (the Master's Restaurant switch on the category decides).
-- Shop staff sign in for one shop only, following Team (0046): the vendor invites a phone number, the person signs in with it and taps Join shop.
-- Shop staff never read the orders table. store_board() gives them the orders to prepare without prices or customer data; the one amount they see
-- is what to collect on a pickup paid in cash. New = requested, Preparing = accepted, Ready = accepted with ready_at set.
-- Limits (change here): 10 Shop staff per shop, 20 open invitations, 7 days to accept.

alter type app.user_role add value if not exists 'shop_staff';

alter table categories add column is_restaurant boolean not null default false;
alter table orders add column ready_at timestamptz;

create table shop_staff (
  vendor_id uuid not null references vendors(id) on delete cascade,
  staff_id uuid primary key references profiles(id) on delete cascade,   -- one shop only
  joined_at timestamptz not null default now()
);
create index shop_staff_vendor on shop_staff (vendor_id);

create table shop_staff_invites (
  id uuid primary key default gen_random_uuid(),
  vendor_id uuid not null references vendors(id) on delete cascade,
  phone text not null check (phone ~ '^[0-9]{8,15}$'),
  status text not null default 'open' check (status in ('open', 'accepted', 'revoked')),
  expires_at timestamptz not null default now() + interval '7 days',
  accepted_by uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now()
);
create index shop_staff_invites_vendor on shop_staff_invites (vendor_id, status);

alter table shop_staff enable row level security;
alter table shop_staff_invites enable row level security;
revoke all on shop_staff, shop_staff_invites from anon, authenticated;

-- ===== Who works where =====
create function app.works_at(p_vendor uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from shop_staff s where s.vendor_id = p_vendor and s.staff_id = auth.uid())
$$;
-- The shop this person runs orders for: the one they are Shop staff of, or their own. Null for everybody else.
create function app.my_shop() returns uuid language sql stable security definer set search_path = public as $$
  select coalesce((select s.vendor_id from shop_staff s where s.staff_id = auth.uid()), (select v.id from vendors v where v.id = auth.uid()))
$$;
-- Kitchen / BackStore handles orders with products that go out by delivery or pickup. Services at the customer's place stay in the vendor app.
create function app.is_store_order(p_order orders) returns boolean language sql stable security definer set search_path = public as $$
  select p_order.fulfilment <> 'at_my_place'
     and exists (select 1 from order_items i join offers f on f.id = i.offer_id where i.order_id = p_order.id and f.type = 'product')
$$;
grant execute on function app.works_at(uuid) to authenticated;   -- used inside the order rules, which run as the caller
revoke all on function app.works_at(uuid) from public, anon;
revoke all on function app.my_shop(), app.is_store_order(orders) from public, anon, authenticated;

-- ===== The vendor side: Invite shop staff =====
create function public.invite_shop_staff(p_phone text) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); d text := app.digits(p_phone);
begin
  if caller is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from vendors where id = caller and approved) then raise exception 'only approved vendors can invite shop staff'; end if;
  if not app.is_pro(caller) then raise exception 'this is a Pro feature'; end if;
  if length(d) not between 8 and 15 then raise exception 'write the phone number with 8 to 15 digits'; end if;
  if (select count(*) from shop_staff where vendor_id = caller) >= 10 then raise exception 'your shop staff list is full'; end if;
  update shop_staff_invites set status = 'revoked' where vendor_id = caller and status = 'open' and phone = d;
  if (select count(*) from shop_staff_invites where vendor_id = caller and status = 'open' and expires_at > now()) >= 20 then
    raise exception 'too many open invitations; cancel some first';
  end if;
  insert into shop_staff_invites (vendor_id, phone) values (caller, d);
end $$;

create function public.cancel_shop_staff_invite(p_invite uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update shop_staff_invites set status = 'revoked' where id = p_invite and vendor_id = auth.uid() and status = 'open';
  if not found then raise exception 'invitation not found'; end if;
end $$;

create function public.my_shop_staff() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid();
begin
  if caller is null or not exists (select 1 from vendors where id = caller) then raise exception 'only vendors have shop staff'; end if;
  return jsonb_build_object(
    'staff', coalesce((select jsonb_agg(jsonb_build_object('staff_id', s.staff_id, 'name', p.display_name, 'phone', p.phone, 'joined_at', s.joined_at) order by s.joined_at)
                       from shop_staff s join profiles p on p.id = s.staff_id where s.vendor_id = caller), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'phone', i.phone, 'expires_at', i.expires_at) order by i.created_at desc)
                         from shop_staff_invites i where i.vendor_id = caller and i.status = 'open' and i.expires_at > now()), '[]'::jsonb));
end $$;

-- Someone who stops being Shop staff goes back to a new vendor-app sign-up, as a driver does (0046).
create function app.end_shop_staff(p_staff uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  delete from shop_staff where staff_id = p_staff;
  update profiles set role = 'vendor' where id = p_staff and role::text = 'shop_staff';
  insert into vendors (id, franchise_id) select id, franchise_id from profiles where id = p_staff and role = 'vendor' and franchise_id is not null on conflict (id) do nothing;
end $$;
revoke all on function app.end_shop_staff(uuid) from public, anon, authenticated;

create function public.remove_shop_staff(p_staff uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from shop_staff where vendor_id = auth.uid() and staff_id = p_staff) then raise exception 'that person is not your shop staff'; end if;
  perform app.end_shop_staff(p_staff);
end $$;

-- ===== The staff side: Join shop, Leave shop =====
create function public.my_shop_invites() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'vendor' or app.has_shop(caller) then return '[]'::jsonb; end if;
  return coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'shop_name', v.shop_name) order by i.created_at desc)
                   from shop_staff_invites i join vendors v on v.id = i.vendor_id
                   where i.status = 'open' and i.expires_at > now() and v.approved and app.same_phone(i.phone, me.phone)), '[]'::jsonb);
end $$;

create function public.join_shop(p_invite uuid) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; inv shop_staff_invites%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller for update;
  if me.role::text = 'shop_staff' then raise exception 'you already work for a shop; leave it first'; end if;
  if me.id is null or me.role <> 'vendor' then raise exception 'this account cannot join a shop; sign in with another phone number'; end if;
  if app.has_shop(caller) then raise exception 'this phone already has a shop, so it cannot join another one'; end if;
  select * into inv from shop_staff_invites where id = p_invite for update;
  if inv.id is null or inv.status <> 'open' or inv.expires_at <= now() or not app.same_phone(inv.phone, me.phone) then raise exception 'this invitation is not valid any more'; end if;
  select * into v from vendors where id = inv.vendor_id for update;
  if v.id is null or not v.approved then raise exception 'this invitation is not valid any more'; end if;
  if (select count(*) from shop_staff where vendor_id = v.id) >= 10 then raise exception 'the shop staff list of this shop is full'; end if;
  insert into shop_staff (vendor_id, staff_id) values (v.id, caller);
  update shop_staff_invites set status = 'accepted', accepted_by = caller where id = inv.id;
  update profiles set role = 'shop_staff', franchise_id = v.franchise_id where id = caller;
  delete from vendors where id = caller;                    -- the empty shop row of a new sign-up
  perform app.queue_message(v.id, 'staff.joined', '{}'::jsonb, jsonb_build_object('screen', 'team'));
end $$;

create function public.leave_shop() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from shop_staff where staff_id = auth.uid()) then raise exception 'you do not work for a shop'; end if;
  perform app.end_shop_staff(auth.uid());
end $$;

-- ===== The orders =====
-- Everything the app shows, in one answer. Null when this person has no shop to work for. No prices, no customer: only collect_minor on a cash pickup.
create function public.store_board() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare shop uuid := app.my_shop(); v vendors%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = shop;
  if v.id is null or (v.id = auth.uid() and not app.has_shop(v.id)) then return null; end if;
  return jsonb_build_object(
    'shop_name', v.shop_name,
    'kitchen', coalesce((select c.is_restaurant from categories c where c.id = v.category_id), false),
    'is_vendor', v.id = auth.uid(),
    'drivers', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone,
                           'open_jobs', (select count(*) from orders o where o.vendor_id = v.id and o.assigned_driver = m.driver_id and o.status not in ('done', 'cancelled'))) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = v.id), '[]'::jsonb),
    'orders', coalesce((select jsonb_agg(jsonb_build_object(
                          'id', o.id, 'status', o.status, 'created_at', o.created_at, 'ready_at', o.ready_at, 'fulfilment', o.fulfilment, 'driver_id', o.assigned_driver,
                          'collect_minor', case when o.fulfilment = 'pickup' and o.payment_method = 'cash' then o.locked_price_minor + o.approved_extras_minor end,
                          'currency', o.currency,
                          'items', (select jsonb_agg(jsonb_build_object('title', i.title, 'quantity', i.quantity, 'choices', (select coalesce(jsonb_agg(c->>'title'), '[]'::jsonb) from jsonb_array_elements(i.choices) c)) order by i.title, i.id)
                                    from order_items i where i.order_id = o.id)) order by o.created_at)
                        from orders o where o.vendor_id = v.id and o.status not in ('done', 'cancelled') and app.is_store_order(o)), '[]'::jsonb));
end $$;

-- The order, locked, when it belongs to this person's shop and to Kitchen / BackStore.
create function app.store_order(p_order uuid) returns orders
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.vendor_id is distinct from app.my_shop() or not app.is_store_order(o) then raise exception 'order not found'; end if;
  return o;
end $$;
revoke all on function app.store_order(uuid) from public, anon, authenticated;

-- Accept or Decline a new order. Only while it is New: after that only the vendor can cancel, in the vendor app.
create function public.store_answer(p_order uuid, p_accept boolean) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype := app.store_order(p_order); wanted app.order_status := case when p_accept then 'accepted' else 'cancelled' end;
begin
  if p_accept is null then raise exception 'not allowed'; end if;
  if o.status <> 'requested' then raise exception 'illegal order transition % -> %', o.status, wanted; end if;
  update orders set status = wanted where id = o.id;
end $$;

-- Ready, or back to Preparing after a mistake. The driver and a customer who picks it up hear that it is ready.
create function public.store_ready(p_order uuid, p_ready boolean) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype := app.store_order(p_order);
begin
  if p_ready is null then raise exception 'not allowed'; end if;
  if o.status <> 'accepted' then raise exception 'illegal order transition % -> ready', o.status; end if;
  if p_ready = (o.ready_at is not null) then return; end if;
  perform set_config('app.order_internal', '1', true);
  update orders set ready_at = case when p_ready then now() end where id = o.id;
  perform set_config('app.order_internal', '', true);
  if not p_ready then return; end if;
  if o.fulfilment = 'pickup' then
    perform app.queue_message(o.customer_id, 'order.ready_pickup', '{}'::jsonb, jsonb_build_object('orderId', o.id));
  elsif o.assigned_driver is not null then
    perform app.queue_message(o.assigned_driver, 'job.ready', '{}'::jsonb, jsonb_build_object('orderId', o.id));
  end if;
end $$;

-- A pickup is handed over at the counter: the proof photo (already uploaded) as for every order, and the customer's code when they show it.
create function public.store_hand_over(p_order uuid, p_photo text, p_code text default null) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype := app.store_order(p_order); typed text := nullif(btrim(p_code), '');
begin
  if o.fulfilment <> 'pickup' then raise exception 'only a pickup is handed over in the shop'; end if;
  if not (o.status = 'started' or (o.status = 'accepted' and o.ready_at is not null)) then raise exception 'illegal order transition % -> done', o.status; end if;
  if typed is not null and typed is distinct from (select code from order_completion_codes where order_id = o.id) then raise exception 'wrong code'; end if;
  if o.status = 'accepted' then update orders set status = 'started' where id = o.id; end if;  -- 'started' already when the vendor pressed Start work
  perform public.add_order_photo(o.id, 'proof', p_photo);
  update orders set status = 'done' where id = o.id;
  if typed is not null then
    perform set_config('app.order_internal', '1', true);
    update orders set completion_confirmed_at = now(), completion_method = 'code' where id = o.id;
    perform set_config('app.order_internal', '', true);
  end if;
end $$;

-- ===== Existing rules that now know Shop staff =====
-- ready_at changes only through store_ready; an order declined by Shop staff counts as declined by the vendor.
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
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor
       or new.ready_at is distinct from old.ready_at then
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
        new.cancel_reason := case when caller = old.vendor_id or app.works_at(old.vendor_id) then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency or new.delivery_fee_minor is distinct from old.delivery_fee_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;
-- The proof photo of a pickup may be added by Shop staff (0048 had the vendor and the assigned driver).
create or replace function app.order_folder_access(folder text, vendor_only boolean) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from orders o where o.id = folder::uuid
      and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver) or (o.fulfilment = 'pickup' and app.works_at(o.vendor_id))
           or (not vendor_only and (o.customer_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))))
  ) else false end
$$;
create or replace function public.add_order_photo(p_order uuid, p_kind app.photo_kind, p_path text, p_lat double precision default null, p_lng double precision default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or (o.vendor_id <> caller and not app.drives(o.vendor_id, o.assigned_driver) and not (o.fulfilment = 'pickup' and app.works_at(o.vendor_id))) then raise exception 'only the provider can add photos to this order'; end if;
  if o.status not in ('arrived','started') then raise exception 'photos can be added once you have arrived and until the job is done'; end if;
  if p_path is null or p_path !~ ('^' || p_order::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if (select count(*) from order_photos where order_id = p_order) >= 30 then raise exception 'too many photos on this order'; end if;
  insert into order_photos (order_id, franchise_id, kind, path, taken_by, lat, lng)
  values (p_order, o.franchise_id, p_kind, p_path, caller, p_lat, p_lng) returning id into new_id;
  return new_id;
end $$;
-- Assign: the vendor, or Shop staff of that shop (Manual).
create or replace function public.assign_order(p_order uuid, p_driver uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.vendor_id is distinct from app.my_shop() then raise exception 'order not found'; end if;
  if o.status <> 'accepted' then raise exception 'an order can be assigned after you accept it and before it is on the way'; end if;
  if p_driver is not null and not exists (select 1 from team_members where vendor_id = o.vendor_id and driver_id = p_driver) then
    raise exception 'that driver is not on your Team';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set assigned_driver = p_driver where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;
-- Shop staff hear about a new order too. The items are saved after the order, so this looks at the first product of the order.
create function app.push_new_store_order() returns trigger language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  select * into o from orders where id = new.order_id;
  if o.status = 'requested' and o.fulfilment <> 'at_my_place' and exists (select 1 from offers where id = new.offer_id and type = 'product')
     and not exists (select 1 from order_items i join offers f on f.id = i.offer_id where i.order_id = o.id and i.id <> new.id and f.type = 'product') then
    perform app.queue_message(s.staff_id, 'order.new_request', '{}'::jsonb, jsonb_build_object('orderId', o.id)) from shop_staff s where s.vendor_id = o.vendor_id;
  end if;
  return null;
end $$;
create trigger order_items_push_store after insert on order_items for each row execute function app.push_new_store_order();
revoke all on function app.push_new_store_order() from public, anon, authenticated;

-- ===== Messages =====
insert into message_templates (key, title_en, body_en) values
  ('order.ready_pickup', 'Your order is ready', 'You can pick it up now. Show your code at the counter.'),
  ('job.ready', 'An order is ready', 'You can collect it from the shop now.'),
  ('staff.joined', 'New shop staff', 'Someone you invited joined your shop.')
on conflict (key) do nothing;
insert into message_template_texts (key, language_code, title, body, source) values
  ('order.ready_pickup', 'th', 'คำสั่งซื้อของคุณพร้อมแล้ว', 'มารับได้เลย กรุณาแสดงรหัสของคุณที่เคาน์เตอร์', 'typed'),
  ('job.ready', 'th', 'คำสั่งซื้อพร้อมแล้ว', 'ไปรับของที่ร้านได้เลย', 'typed'),
  ('staff.joined', 'th', 'มีพนักงานร้านคนใหม่', 'คนที่คุณเชิญเข้าร่วมร้านแล้ว', 'typed')
on conflict (key, language_code) do nothing;

-- The new app can receive notifications.
alter table device_push_tokens drop constraint device_push_tokens_app_check;
alter table device_push_tokens add constraint device_push_tokens_app_check check (app in ('customer', 'vendor', 'store'));

revoke all on function public.invite_shop_staff(text), public.cancel_shop_staff_invite(uuid), public.my_shop_staff(), public.remove_shop_staff(uuid), public.my_shop_invites(), public.join_shop(uuid),
  public.leave_shop(), public.store_board(), public.store_answer(uuid, boolean), public.store_ready(uuid, boolean), public.store_hand_over(uuid, text, text) from public, anon;
grant execute on function public.invite_shop_staff(text), public.cancel_shop_staff_invite(uuid), public.my_shop_staff(), public.remove_shop_staff(uuid), public.my_shop_invites(), public.join_shop(uuid),
  public.leave_shop(), public.store_board(), public.store_answer(uuid, boolean), public.store_ready(uuid, boolean), public.store_hand_over(uuid, text, text) to authenticated;
