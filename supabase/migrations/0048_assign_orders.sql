-- 0048: Assign orders to Team drivers (Phase 36A).
-- orders.assigned_driver is empty when the vendor does the job. A driver is "working" an order only while still on that vendor's Team, so a driver who
-- leaves or is removed loses sight of every order at once; open orders go back to the vendor and finished ones keep the name for the history.
-- A driver may: read the order, its items and photos, the customer's exact location once accepted, write the live pin, add photos, move the status
-- on_the_way -> arrived -> started -> done, and confirm completion with the code. A driver may NOT: cancel, accept, change price or assignment,
-- propose extras, mark paid, or chat (the chat stays between customer and vendor).

alter table orders add column assigned_driver uuid references profiles(id) on delete set null;
create index orders_assigned_driver_idx on orders (assigned_driver) where assigned_driver is not null;

-- True for the signed-in driver of an order of this vendor, who is still on that vendor's Team.
create function app.drives(p_vendor uuid, p_driver uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select p_driver is not null and p_driver = auth.uid()
     and exists (select 1 from team_members m where m.vendor_id = p_vendor and m.driver_id = p_driver)
$$;

-- ===== Who can read and write what =====
drop policy orders_party on orders;
create policy orders_party on orders for select to authenticated
  using (customer_id = auth.uid() or vendor_id = auth.uid() or app.drives(vendor_id, assigned_driver) or app.is_master() or app.is_staff_of(franchise_id));
drop policy orders_vendor_update on orders;
create policy orders_vendor_update on orders for update to authenticated
  using (vendor_id = auth.uid() or customer_id = auth.uid() or app.drives(vendor_id, assigned_driver) or app.is_master())
  with check (vendor_id = auth.uid() or customer_id = auth.uid() or app.drives(vendor_id, assigned_driver) or app.is_master());

drop policy private_loc_vendor_after_accept on order_private_location;
create policy private_loc_vendor_after_accept on order_private_location for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status <> 'requested' and o.status <> 'cancelled'));

drop policy live_loc_vendor_write on vendor_live_location;
create policy live_loc_vendor_write on vendor_live_location for all to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status = 'on_the_way'))
  with check (exists (select 1 from orders o where o.id = order_id and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)) and o.status = 'on_the_way'));

drop policy items_party_read on order_items;
create policy items_party_read on order_items for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver) or app.is_master() or app.is_staff_of(o.franchise_id))));
drop policy extras_party_read on order_extras;
create policy extras_party_read on order_extras for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver) or app.is_master() or app.is_staff_of(o.franchise_id))));
drop policy order_photos_read on order_photos;
create policy order_photos_read on order_photos for select to authenticated
  using (exists (select 1 from orders o where o.id = order_id and (o.customer_id = auth.uid() or o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)))
         or app.is_master() or app.is_staff_of(franchise_id));

-- Photo files (storage) follow the same rule: the folder is the order id.
create or replace function app.order_folder_access(folder text, vendor_only boolean) returns boolean language sql stable security definer set search_path = public as $$
  select case when app.is_uuid_text(folder) then exists (
    select 1 from orders o where o.id = folder::uuid
      and (o.vendor_id = auth.uid() or app.drives(o.vendor_id, o.assigned_driver)
           or (not vendor_only and (o.customer_id = auth.uid() or app.is_master() or app.is_staff_of(o.franchise_id))))
  ) else false end
$$;

-- The assignment and the driver's limits are enforced in the database, not in the app.
create function app.guard_assignment() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is null or internal or app.is_master() then return new; end if;
  if new.assigned_driver is distinct from old.assigned_driver then raise exception 'orders are assigned with Assign only'; end if;
  if caller is distinct from old.vendor_id and app.drives(old.vendor_id, old.assigned_driver)
     and new.status is distinct from old.status and new.status not in ('on_the_way', 'arrived', 'started', 'done') then
    raise exception 'drivers can only move a job forward; the vendor accepts and cancels';
  end if;
  return new;
end $$;
create trigger orders_guard_assignment before update on orders for each row execute function app.guard_assignment();

-- Open orders go back to the vendor when the driver leaves the Team or is removed.
create function app.free_driver_orders() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform set_config('app.order_internal', '1', true);
  update orders set assigned_driver = null where assigned_driver = old.driver_id and vendor_id = old.vendor_id and status not in ('done', 'cancelled');
  perform set_config('app.order_internal', '', true);
  return old;
end $$;
create trigger team_members_free_orders after delete on team_members for each row execute function app.free_driver_orders();

-- ===== Functions =====
create function public.assign_order(p_order uuid, p_driver uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order for update;
  if o.id is null or o.vendor_id <> caller then raise exception 'order not found'; end if;
  if o.status <> 'accepted' then raise exception 'an order can be assigned after you accept it and before it is on the way'; end if;
  if p_driver is not null and not exists (select 1 from team_members where vendor_id = caller and driver_id = p_driver) then
    raise exception 'that driver is not on your Team';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set assigned_driver = p_driver where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;

-- Who is on an order, for the people who may see them: the customer, vendor and Master see the driver; the driver and Master see the customer's name.
create function public.order_people(p_order uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; is_driver boolean; seen_driver jsonb; seen_customer jsonb;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  is_driver := app.drives(o.vendor_id, o.assigned_driver);
  if o.id is null or not (caller in (o.customer_id, o.vendor_id) or is_driver or app.is_master() or app.is_staff_of(o.franchise_id)) then raise exception 'order not found'; end if;
  if o.assigned_driver is not null and o.status not in ('requested', 'cancelled') then
    select jsonb_build_object('id', p.id, 'name', p.display_name) into seen_driver from profiles p where p.id = o.assigned_driver;
  end if;
  if is_driver or app.is_master() or app.is_staff_of(o.franchise_id) then
    select jsonb_build_object('name', p.display_name) into seen_customer from profiles p where p.id = o.customer_id;
  end if;
  return jsonb_build_object('driver', seen_driver, 'customer', seen_customer);
end $$;

-- Photos: the vendor or the assigned driver (was: the vendor only). The message text is unchanged because the app and tests match on it.
create or replace function public.add_order_photo(p_order uuid, p_kind app.photo_kind, p_path text, p_lat double precision default null, p_lng double precision default null)
returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or (o.vendor_id <> caller and not app.drives(o.vendor_id, o.assigned_driver)) then raise exception 'only the provider can add photos to this order'; end if;
  if o.status not in ('arrived','started') then raise exception 'photos can be added once you have arrived and until the job is done'; end if;
  if p_path is null or p_path !~ ('^' || p_order::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  if (select count(*) from order_photos where order_id = p_order) >= 30 then raise exception 'too many photos on this order'; end if;
  insert into order_photos (order_id, franchise_id, kind, path, taken_by, lat, lng)
  values (p_order, o.franchise_id, p_kind, p_path, caller, p_lat, p_lng) returning id into new_id;
  return new_id;
end $$;

-- Completion: the vendor or the assigned driver enters the code the customer shows; the customer can confirm without it.
create or replace function public.confirm_completion(p_order uuid, p_code text default null) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; real_code text; method text; worker boolean;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  worker := auth.uid() = o.vendor_id or app.drives(o.vendor_id, o.assigned_driver);
  if not worker and auth.uid() is distinct from o.customer_id then raise exception 'not allowed'; end if;
  if o.status not in ('started', 'done') then raise exception 'the job has not started yet'; end if;
  if o.completion_confirmed_at is not null then return; end if;
  if worker then
    select code into real_code from order_completion_codes where order_id = p_order;
    if p_code is null or p_code is distinct from real_code then raise exception 'wrong code'; end if;
    method := 'code';
  else
    method := 'customer';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set completion_confirmed_at = now(), completion_method = method where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;

revoke all on function public.assign_order(uuid, uuid), public.order_people(uuid) from public, anon;
grant execute on function public.assign_order(uuid, uuid), public.order_people(uuid) to authenticated;
