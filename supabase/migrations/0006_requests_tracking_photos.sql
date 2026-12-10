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
