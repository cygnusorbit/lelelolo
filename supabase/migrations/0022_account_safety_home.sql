-- 0022 (Phase 17): Grab-style Account, Settings, Safety and Home.
-- Profile edit (name, email, preferred payment), Saved Places, emergency contacts, SOS alerts, account settings the Master sets
-- (emergency numbers, help contact, limits), home promos for the carousel, two new home widgets (wallet, promos),
-- "log out of all devices" (removes every push token of the person), and the data export now includes the new tables.
-- Apps change these tables only through the functions below. Saved places and emergency contacts are private: only their owner reads them.

-- ===== Account settings (one row, the Master changes it on the website) =====
create table account_settings (
  id boolean primary key default true check (id),
  police_number text not null default '191' check (police_number ~ '^[0-9]{3,6}$'),
  ambulance_number text not null default '1669' check (ambulance_number ~ '^[0-9]{3,6}$'),
  support_phone text check (support_phone is null or support_phone ~ '^\+?[0-9]{6,15}$'),
  support_email text check (support_email is null or (char_length(support_email) <= 254 and support_email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$')),
  max_saved_places integer not null default 20 check (max_saved_places between 1 and 100),
  max_emergency_contacts integer not null default 5 check (max_emergency_contacts between 1 and 20),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null
);
insert into account_settings default values;
alter table account_settings enable row level security;
create policy account_settings_read on account_settings for select to anon, authenticated using (true);
grant select on account_settings to anon, authenticated;
revoke insert, update, delete on account_settings from anon, authenticated;

create function public.set_account_settings(p_police text, p_ambulance text, p_support_phone text, p_support_email text, p_max_places integer, p_max_contacts integer) returns void
language plpgsql security definer set search_path = public as $$
declare
  v_police text := btrim(coalesce(p_police, '')); v_ambulance text := btrim(coalesce(p_ambulance, ''));
  v_phone text := nullif(regexp_replace(coalesce(p_support_phone, ''), '[\s\-().]', '', 'g'), '');
  v_email text := nullif(lower(btrim(coalesce(p_support_email, ''))), '');
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if v_police !~ '^[0-9]{3,6}$' or v_ambulance !~ '^[0-9]{3,6}$' then raise exception 'emergency numbers must be 3 to 6 digits'; end if;
  if v_phone is not null and v_phone !~ '^\+?[0-9]{6,15}$' then raise exception 'phone number looks wrong'; end if;
  if v_email is not null and (char_length(v_email) > 254 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$') then raise exception 'email address looks wrong'; end if;
  if p_max_places is null or p_max_places not between 1 and 100 or p_max_contacts is null or p_max_contacts not between 1 and 20 then raise exception 'limit out of range'; end if;
  update account_settings set police_number = v_police, ambulance_number = v_ambulance, support_phone = v_phone, support_email = v_email,
    max_saved_places = p_max_places, max_emergency_contacts = p_max_contacts, updated_at = now(), updated_by = auth.uid()
  where id;
end $$;

-- ===== Profile: name, email, preferred payment =====
alter table profiles
  add column email text,
  add column preferred_payment app.payment_method;
alter table profiles add constraint profiles_display_name_len check (display_name is null or char_length(display_name) between 1 and 60) not valid;
alter table profiles add constraint profiles_email_format check (email is null or (char_length(email) <= 254 and email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'));

-- People edit their own profile only through this function: the update policy from 0004 let a person rewrite their own phone,
-- which other people rely on after an order is accepted. Phone changes need a new sign-in code (not built), so it is no longer writable.
drop policy if exists profiles_self_update on profiles;
revoke update on profiles from authenticated;

create function public.update_my_profile(p_name text, p_email text, p_preferred_payment app.payment_method) returns void
language plpgsql security definer set search_path = public as $$
declare v_name text := nullif(btrim(coalesce(p_name, '')), ''); v_email text := nullif(lower(btrim(coalesce(p_email, ''))), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if v_name is not null and char_length(v_name) > 60 then raise exception 'name is too long'; end if;
  if v_email is not null and (char_length(v_email) > 254 or v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$') then raise exception 'email address looks wrong'; end if;
  update profiles set display_name = v_name, email = v_email, preferred_payment = p_preferred_payment where id = auth.uid();
  if not found then raise exception 'profile not found'; end if;
end $$;

-- ===== Saved places =====
create table saved_places (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  kind text not null check (kind in ('home', 'work', 'other')),
  label text not null check (char_length(label) between 1 and 40),
  address text not null default '' check (char_length(address) <= 200),
  note text not null default '' check (char_length(note) <= 200),
  lat double precision not null check (lat between -90 and 90),
  lng double precision not null check (lng between -180 and 180),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index saved_places_user_idx on saved_places (user_id, created_at);
-- One Home and one Work per person; any number of other places up to the limit.
create unique index saved_places_one_home_work on saved_places (user_id, kind) where kind in ('home', 'work');
alter table saved_places enable row level security;
create policy saved_places_own on saved_places for select to authenticated using (user_id = auth.uid());
grant select on saved_places to authenticated;
revoke insert, update, delete on saved_places from anon, authenticated;

-- New place when p_id is null, otherwise an edit of one of the caller's places. Returns the place id.
create function public.save_place(p_id uuid, p_kind text, p_label text, p_address text, p_note text, p_lat double precision, p_lng double precision) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_label text := btrim(coalesce(p_label, '')); v_max integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_kind is null or p_kind not in ('home', 'work', 'other') then raise exception 'unknown place type'; end if;
  if v_label = '' then raise exception 'give the place a name'; end if;
  if p_lat is null or p_lng is null or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'place location is missing'; end if;
  if p_kind in ('home', 'work') and exists (select 1 from saved_places where user_id = auth.uid() and kind = p_kind and id is distinct from p_id) then
    raise exception 'you already have a % place', p_kind;
  end if;
  if p_id is null then
    select max_saved_places into v_max from account_settings where id;
    if (select count(*) from saved_places where user_id = auth.uid()) >= v_max then raise exception 'saved places limit reached'; end if;
    insert into saved_places (user_id, kind, label, address, note, lat, lng)
      values (auth.uid(), p_kind, v_label, btrim(coalesce(p_address, '')), btrim(coalesce(p_note, '')), p_lat, p_lng) returning id into v_id;
  else
    update saved_places set kind = p_kind, label = v_label, address = btrim(coalesce(p_address, '')), note = btrim(coalesce(p_note, '')), lat = p_lat, lng = p_lng, updated_at = now()
      where id = p_id and user_id = auth.uid() returning id into v_id;
    if v_id is null then raise exception 'place not found'; end if;
  end if;
  return v_id;
end $$;

create function public.delete_place(p_id uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from saved_places where id = p_id and user_id = auth.uid();
  if not found then raise exception 'place not found'; end if;
end $$;

-- ===== Emergency contacts =====
create table emergency_contacts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 60),
  phone text not null check (phone ~ '^\+?[0-9]{6,15}$'),
  created_at timestamptz not null default now()
);
create index emergency_contacts_user_idx on emergency_contacts (user_id, created_at);
alter table emergency_contacts enable row level security;
create policy emergency_contacts_own on emergency_contacts for select to authenticated using (user_id = auth.uid());
grant select on emergency_contacts to authenticated;
revoke insert, update, delete on emergency_contacts from anon, authenticated;

-- Phone numbers are stored as digits with an optional leading +; spaces and dashes the person typed are removed.
create function public.save_emergency_contact(p_id uuid, p_name text, p_phone text) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_name text := btrim(coalesce(p_name, '')); v_phone text := regexp_replace(coalesce(p_phone, ''), '[\s\-().]', '', 'g'); v_max integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if v_name = '' or char_length(v_name) > 60 then raise exception 'contact name is missing or too long'; end if;
  if v_phone !~ '^\+?[0-9]{6,15}$' then raise exception 'phone number looks wrong'; end if;
  if p_id is null then
    select max_emergency_contacts into v_max from account_settings where id;
    if (select count(*) from emergency_contacts where user_id = auth.uid()) >= v_max then raise exception 'emergency contacts limit reached'; end if;
    insert into emergency_contacts (user_id, name, phone) values (auth.uid(), v_name, v_phone) returning id into v_id;
  else
    update emergency_contacts set name = v_name, phone = v_phone where id = p_id and user_id = auth.uid() returning id into v_id;
    if v_id is null then raise exception 'contact not found'; end if;
  end if;
  return v_id;
end $$;

create function public.delete_emergency_contact(p_id uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from emergency_contacts where id = p_id and user_id = auth.uid();
  if not found then raise exception 'contact not found'; end if;
end $$;

-- ===== SOS alerts =====
-- Pressing SOS in the Safety Centre records an alert for the franchise team and the Master (website: Safety). The phone also offers
-- to call the police or ambulance number and to text the person's emergency contacts; those happen on the phone, not here.
create table sos_alerts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  franchise_id uuid references franchises(id),
  order_id uuid references orders(id) on delete set null,
  lat double precision check (lat is null or lat between -90 and 90),
  lng double precision check (lng is null or lng between -180 and 180),
  status text not null default 'open' check (status in ('open', 'closed')),
  note text check (note is null or char_length(note) <= 500),
  created_at timestamptz not null default now(),
  handled_at timestamptz,
  handled_by uuid references profiles(id) on delete set null
);
create index sos_alerts_franchise_idx on sos_alerts (franchise_id, status, created_at desc);
alter table sos_alerts enable row level security;
create policy sos_alerts_read on sos_alerts for select to authenticated using (user_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
grant select on sos_alerts to authenticated;
revoke insert, update, delete on sos_alerts from anon, authenticated;

-- Pressing again while an alert from the last 10 minutes is still open returns that alert (and updates its location) instead of a new one.
create function public.raise_sos(p_order uuid, p_lat double precision, p_lng double precision) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_fid uuid; v_lat double precision; v_lng double precision;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_order is not null and not exists (select 1 from orders where id = p_order and (customer_id = auth.uid() or vendor_id = auth.uid())) then
    raise exception 'order not found';
  end if;
  if p_lat is not null and p_lng is not null and p_lat between -90 and 90 and p_lng between -180 and 180 then v_lat := p_lat; v_lng := p_lng; end if;
  select id into v_id from sos_alerts where user_id = auth.uid() and status = 'open' and created_at > now() - interval '10 minutes' order by created_at desc limit 1;
  if v_id is not null then
    update sos_alerts set lat = coalesce(v_lat, lat), lng = coalesce(v_lng, lng), order_id = coalesce(p_order, order_id) where id = v_id;
    return v_id;
  end if;
  select coalesce((select franchise_id from orders where id = p_order), franchise_id) into v_fid from profiles where id = auth.uid();
  insert into sos_alerts (user_id, franchise_id, order_id, lat, lng) values (auth.uid(), v_fid, p_order, v_lat, v_lng) returning id into v_id;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data)
    select p.id, 'alerts', 'SOS alert', 'Someone pressed SOS. Open Safety on the website.', 'แจ้งเหตุฉุกเฉิน (SOS)', 'มีผู้กดปุ่ม SOS โปรดเปิดหน้า Safety บนเว็บไซต์', jsonb_build_object('sosId', v_id)
    from profiles p where p.role = 'master' or (p.role = 'franchise' and p.franchise_id is not distinct from v_fid and v_fid is not null);
  return v_id;
end $$;

create function public.close_sos(p_id uuid, p_note text) returns void
language plpgsql security definer set search_path = public as $$
declare v_fid uuid;
begin
  select franchise_id into v_fid from sos_alerts where id = p_id;
  if not found then raise exception 'alert not found'; end if;
  if not (app.is_master() or app.is_staff_of(v_fid)) then raise exception 'not allowed'; end if;
  update sos_alerts set status = 'closed', note = nullif(btrim(coalesce(p_note, '')), ''), handled_at = now(), handled_by = auth.uid() where id = p_id and status = 'open';
  if not found then raise exception 'alert already closed'; end if;
end $$;

-- ===== Home promos (the carousel under the search bar) =====
-- Master: promos for everyone (franchise null) or for one franchise. Franchise staff: promos for their own franchise only.
create table home_promos (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid references franchises(id) on delete cascade,
  title_en text not null check (char_length(title_en) between 1 and 60),
  title_th text not null check (char_length(title_th) between 1 and 60),
  body_en text not null default '' check (char_length(body_en) <= 160),
  body_th text not null default '' check (char_length(body_th) <= 160),
  action text not null check (action in ('look_around', 'request_now', 'rewards', 'invite', 'affiliate', 'category')),
  category_id uuid references categories(id) on delete cascade,
  starts_at timestamptz not null default now(),
  ends_at timestamptz,
  sort_order integer not null default 0 check (sort_order between 0 and 10000),
  active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  constraint home_promos_category check ((action = 'category') = (category_id is not null)),
  constraint home_promos_dates check (ends_at is null or ends_at > starts_at)
);
create index home_promos_live_idx on home_promos (franchise_id, sort_order) where active;
alter table home_promos enable row level security;
create policy home_promos_read on home_promos for select to anon, authenticated
  using ((active and starts_at <= now() and (ends_at is null or ends_at > now())) or app.is_master() or app.is_staff_of(franchise_id));
grant select on home_promos to anon, authenticated;
revoke insert, update, delete on home_promos from anon, authenticated;

create function app.can_edit_promo(p_franchise uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select case when p_franchise is null then app.is_master() else app.is_master() or app.is_staff_of(p_franchise) end $$;

create function public.save_promo(p_id uuid, p_franchise uuid, p_title_en text, p_title_th text, p_body_en text, p_body_th text, p_action text, p_category uuid,
  p_starts_at timestamptz, p_ends_at timestamptz, p_sort integer, p_active boolean) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_old uuid;
begin
  if not app.can_edit_promo(p_franchise) then raise exception 'not allowed'; end if;
  if p_id is not null then
    select franchise_id into v_old from home_promos where id = p_id;
    if not found then raise exception 'promo not found'; end if;
    if not app.can_edit_promo(v_old) then raise exception 'not allowed'; end if;
  end if;
  if p_action = 'category' and p_category is null then raise exception 'choose the category this promo opens'; end if;
  if p_ends_at is not null and p_ends_at <= coalesce(p_starts_at, now()) then raise exception 'the end must be after the start'; end if;
  if p_id is null then
    insert into home_promos (franchise_id, title_en, title_th, body_en, body_th, action, category_id, starts_at, ends_at, sort_order, active, updated_by)
    values (p_franchise, btrim(p_title_en), btrim(p_title_th), btrim(coalesce(p_body_en, '')), btrim(coalesce(p_body_th, '')), p_action,
            case when p_action = 'category' then p_category end, coalesce(p_starts_at, now()), p_ends_at, coalesce(p_sort, 0), coalesce(p_active, true), auth.uid())
    returning id into v_id;
  else
    update home_promos set franchise_id = p_franchise, title_en = btrim(p_title_en), title_th = btrim(p_title_th), body_en = btrim(coalesce(p_body_en, '')),
      body_th = btrim(coalesce(p_body_th, '')), action = p_action, category_id = case when p_action = 'category' then p_category end,
      starts_at = coalesce(p_starts_at, starts_at), ends_at = p_ends_at, sort_order = coalesce(p_sort, 0), active = coalesce(p_active, true), updated_by = auth.uid()
    where id = p_id returning id into v_id;
  end if;
  return v_id;
end $$;

create function public.delete_promo(p_id uuid) returns void
language plpgsql security definer set search_path = public as $$
declare v_fid uuid;
begin
  select franchise_id into v_fid from home_promos where id = p_id;
  if not found then raise exception 'promo not found'; end if;
  if not app.can_edit_promo(v_fid) then raise exception 'not allowed'; end if;
  delete from home_promos where id = p_id;
end $$;

-- The promos the caller's home shows now: everyone's plus their own franchise's (guests: everyone's only), in order.
create function public.my_home_promos() returns setof home_promos
language sql stable security definer set search_path = public as $$
  select * from home_promos
  where active and starts_at <= now() and (ends_at is null or ends_at > now())
    and (franchise_id is null or franchise_id = app.my_franchise())
  order by sort_order, created_at
$$;

-- ===== Home widgets: wallet strip and promo carousel =====
-- Keep in step with CUSTOMER_WIDGETS in packages/types/src/appearance.ts.
create or replace function app.default_home_widgets(p_app text) returns table (widget_key text, sort_order integer)
language sql immutable set search_path = public as $$
  select t.k, (t.o * 10)::integer
  from unnest(case p_app
    when 'customer' then array['wallet', 'services', 'promos', 'request_now', 'promo_invite', 'nearby', 'map_preview', 'coins', 'recent_orders']
    when 'vendor' then array['today', 'new_requests', 'upcoming_orders', 'rating', 'coins']
    else array[]::text[] end) with ordinality as t(k, o)
$$;
-- Lists saved before this migration get the two new widgets switched on: the wallet first, the promos right after the services.
insert into home_widgets (app, widget_key, franchise_id, enabled, sort_order)
  select 'customer', n.k, l.franchise_id, true, case n.k when 'wallet' then greatest(coalesce(l.first_sort, 0) - 5, 0) else coalesce(l.services_sort, 0) + 5 end
  from (select franchise_id, min(sort_order) as first_sort, min(sort_order) filter (where widget_key = 'services') as services_sort
        from home_widgets where app = 'customer' group by franchise_id) l
  cross join (values ('wallet'), ('promos')) n(k)
  where not exists (select 1 from home_widgets w where w.app = 'customer' and w.widget_key = n.k and w.franchise_id is not distinct from l.franchise_id);

-- ===== Log out of all devices =====
-- Called before the sign-out that ends every session, so no other phone keeps getting this person's notifications.
create function public.remove_all_my_push_tokens() returns integer
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from device_push_tokens where user_id = auth.uid();
  get diagnostics n = row_count;
  return n;
end $$;

-- ===== The data export includes the new tables =====
create or replace function public.export_my_data() returns jsonb
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  return jsonb_build_object(
    'exported_at', now(),
    'profile', (select to_jsonb(p) - 'franchise_id' from profiles p where p.id = u),
    'orders', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'status', o.status, 'locked_price_minor', o.locked_price_minor, 'created_at', o.created_at) order by o.created_at) from orders o where o.customer_id = u or o.vendor_id = u), '[]'::jsonb),
    'reviews_written', coalesce((select jsonb_agg(jsonb_build_object('id', r.id, 'rating', r.rating, 'body', r.body, 'created_at', r.created_at) order by r.created_at) from reviews r where r.customer_id = u), '[]'::jsonb),
    'messages_sent', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'body', m.body, 'created_at', m.created_at) order by m.created_at) from messages m where m.sender_id = u), '[]'::jsonb),
    'feedback', coalesce((select jsonb_agg(jsonb_build_object('kind', f.kind, 'message', f.message, 'created_at', f.created_at) order by f.created_at) from feedback_messages f where f.user_id = u), '[]'::jsonb),
    'blocked_people', (select count(*) from user_blocks where blocker_id = u),
    'consents', (select to_jsonb(c) - 'user_id' from user_consents c where c.user_id = u),
    'coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0),
    'xp', coalesce((select xp from user_xp where user_id = u), 0),
    'saved_places', coalesce((select jsonb_agg(jsonb_build_object('kind', s.kind, 'label', s.label, 'address', s.address, 'note', s.note, 'lat', s.lat, 'lng', s.lng) order by s.created_at) from saved_places s where s.user_id = u), '[]'::jsonb),
    'emergency_contacts', coalesce((select jsonb_agg(jsonb_build_object('name', e.name, 'phone', e.phone) order by e.created_at) from emergency_contacts e where e.user_id = u), '[]'::jsonb),
    'sos_alerts', coalesce((select jsonb_agg(jsonb_build_object('created_at', a.created_at, 'status', a.status) order by a.created_at) from sos_alerts a where a.user_id = u), '[]'::jsonb)
  );
end $$;

-- ===== Who may call what =====
revoke all on function public.set_account_settings(text, text, text, text, integer, integer) from public, anon;
revoke all on function public.update_my_profile(text, text, app.payment_method) from public, anon;
revoke all on function public.save_place(uuid, text, text, text, text, double precision, double precision) from public, anon;
revoke all on function public.delete_place(uuid) from public, anon;
revoke all on function public.save_emergency_contact(uuid, text, text) from public, anon;
revoke all on function public.delete_emergency_contact(uuid) from public, anon;
revoke all on function public.raise_sos(uuid, double precision, double precision) from public, anon;
revoke all on function public.close_sos(uuid, text) from public, anon;
revoke all on function public.save_promo(uuid, uuid, text, text, text, text, text, uuid, timestamptz, timestamptz, integer, boolean) from public, anon;
revoke all on function public.delete_promo(uuid) from public, anon;
revoke all on function public.remove_all_my_push_tokens() from public, anon;
revoke all on function public.export_my_data() from public, anon;
grant execute on function public.set_account_settings(text, text, text, text, integer, integer) to authenticated;
grant execute on function public.update_my_profile(text, text, app.payment_method) to authenticated;
grant execute on function public.save_place(uuid, text, text, text, text, double precision, double precision) to authenticated;
grant execute on function public.delete_place(uuid) to authenticated;
grant execute on function public.save_emergency_contact(uuid, text, text) to authenticated;
grant execute on function public.delete_emergency_contact(uuid) to authenticated;
grant execute on function public.raise_sos(uuid, double precision, double precision) to authenticated;
grant execute on function public.close_sos(uuid, text) to authenticated;
grant execute on function public.save_promo(uuid, uuid, text, text, text, text, text, uuid, timestamptz, timestamptz, integer, boolean) to authenticated;
grant execute on function public.delete_promo(uuid) to authenticated;
grant execute on function public.remove_all_my_push_tokens() to authenticated;
grant execute on function public.export_my_data() to authenticated;
grant execute on function public.my_home_promos() to anon, authenticated;
