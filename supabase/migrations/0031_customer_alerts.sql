-- 0031: customer alerts (Phase 23B): favourites hear about a new offer or coupon (the "shop is open" alert already exists from 0015),
-- and a saved place can ask to hear when a new provider of a category opens nearby. All alerts are kind 'alerts', so the customer's
-- Alerts switch in notification settings turns the phone push off.

-- ===== Favourites: one switch per kind of news =====
alter table favourites add column notify_offer boolean not null default false, add column notify_coupon boolean not null default false;

-- At most 3 alerts per customer per shop per day, whatever the kind. The log keeps no text.
create table favourite_alert_log (
  customer_id uuid not null references profiles(id) on delete cascade,
  vendor_id uuid not null references vendors(id) on delete cascade,
  kind text not null check (kind in ('online', 'offer', 'coupon')),
  sent_at timestamptz not null default now()
);
create index favourite_alert_log_idx on favourite_alert_log (customer_id, vendor_id, sent_at);
alter table favourite_alert_log enable row level security;
revoke all on favourite_alert_log from anon, authenticated; -- hosted Supabase grants new tables to both roles by default

create function app.fav_alert_allowed(p_customer uuid, p_vendor uuid, p_kind text) returns boolean
language plpgsql security definer set search_path = public as $$
begin
  delete from favourite_alert_log where customer_id = p_customer and sent_at < now() - interval '3 days';
  if (select count(*) from favourite_alert_log where customer_id = p_customer and vendor_id = p_vendor and sent_at > now() - interval '24 hours') >= 3 then
    return false;
  end if;
  insert into favourite_alert_log (customer_id, vendor_id, kind) values (p_customer, p_vendor, p_kind);
  return true;
end $$;
revoke all on function app.fav_alert_allowed(uuid, uuid, text) from public, anon, authenticated;

-- The "shop is open" alert keeps its six-hour rule and now also counts toward the daily limit.
create or replace function app.notify_favourites() returns trigger language plpgsql security definer set search_path = public as $$
declare f record;
begin
  if new.online and not old.online and new.approved and new.published then
    for f in select customer_id from favourites where vendor_id = new.id and notify and (last_notified_at is null or last_notified_at < now() - interval '6 hours') loop
      if app.fav_alert_allowed(f.customer_id, new.id, 'online') then
        perform app.queue_push(f.customer_id, 'A shop you follow is open', new.shop_name, 'ร้านที่คุณติดตามเปิดแล้ว', new.shop_name, jsonb_build_object('kind', 'alerts', 'vendorId', new.id));
        update favourites set last_notified_at = now() where customer_id = f.customer_id and vendor_id = new.id;
      end if;
    end loop;
  end if;
  return new;
end $$;

create function app.notify_favourites_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; f record;
begin
  select * into v from vendors where id = new.vendor_id;
  if new.active and v.approved and v.published then
    for f in select customer_id from favourites where vendor_id = v.id and notify_offer loop
      if app.fav_alert_allowed(f.customer_id, v.id, 'offer') then
        perform app.queue_push(f.customer_id, 'A shop you follow has a new offer', v.shop_name, 'ร้านที่คุณติดตามมีข้อเสนอใหม่', v.shop_name, jsonb_build_object('kind', 'alerts', 'vendorId', v.id));
      end if;
    end loop;
  end if;
  return null;
end $$;
create trigger offers_notify_favourites after insert on offers for each row execute function app.notify_favourites_offer();

create function app.notify_favourites_coupon() returns trigger language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype; f record;
begin
  select * into v from vendors where id = new.vendor_id;
  if new.active and (new.expires_at is null or new.expires_at > now()) and v.approved and v.published then
    for f in select customer_id from favourites where vendor_id = v.id and notify_coupon loop
      if app.fav_alert_allowed(f.customer_id, v.id, 'coupon') then
        perform app.queue_push(f.customer_id, 'A shop you follow has a new coupon', v.shop_name, 'ร้านที่คุณติดตามมีคูปองใหม่', v.shop_name, jsonb_build_object('kind', 'alerts', 'vendorId', v.id));
      end if;
    end loop;
  end if;
  return null;
end $$;
create trigger coupons_notify_favourites after insert on vendor_coupons for each row execute function app.notify_favourites_coupon();

revoke all on function app.notify_favourites_offer(), app.notify_favourites_coupon() from public, anon, authenticated;

create function public.set_favourite_alerts(p_vendor uuid, p_online boolean, p_offer boolean, p_coupon boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update favourites set notify = coalesce(p_online, false), notify_offer = coalesce(p_offer, false), notify_coupon = coalesce(p_coupon, false)
  where customer_id = auth.uid() and vendor_id = p_vendor;
  if not found then raise exception 'add this shop to your favourites first'; end if;
end $$;
revoke all on function public.set_favourite_alerts(uuid, boolean, boolean, boolean) from public, anon;
grant execute on function public.set_favourite_alerts(uuid, boolean, boolean, boolean) to authenticated;

-- ===== Saved-place alerts: "tell me when a new <category> opens near <my place>" (off until the customer asks) =====
create table place_alerts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  place_id uuid not null references saved_places(id) on delete cascade,
  category_id uuid not null references categories(id) on delete cascade,
  radius_m integer not null default 3000 check (radius_m between 500 and 20000),
  created_at timestamptz not null default now(),
  unique (place_id, category_id)
);
create index place_alerts_user_idx on place_alerts (user_id);
alter table place_alerts enable row level security;
revoke all on place_alerts from anon, authenticated;
create policy place_alerts_own on place_alerts for select to authenticated using (user_id = auth.uid());
grant select on place_alerts to authenticated;

-- One alert of this kind per person per day, whatever shop or place. The log keeps no text.
create table place_alert_log (user_id uuid not null references profiles(id) on delete cascade, sent_at timestamptz not null default now());
create index place_alert_log_idx on place_alert_log (user_id, sent_at);
alter table place_alert_log enable row level security;
revoke all on place_alert_log from anon, authenticated;

create function public.set_place_alert(p_place uuid, p_category uuid, p_radius integer, p_on boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from saved_places where id = p_place and user_id = auth.uid()) then raise exception 'place not found'; end if;
  if coalesce(p_on, true) then
    if not exists (select 1 from categories where id = p_category and active) then raise exception 'category not found'; end if;
    if p_radius is null or p_radius < 500 or p_radius > 20000 then raise exception 'the distance must be between 500 m and 20 km'; end if;
    if not exists (select 1 from place_alerts where place_id = p_place and category_id = p_category)
       and (select count(*) from place_alerts where user_id = auth.uid()) >= 10 then
      raise exception 'you can have up to 10 place alerts';
    end if;
    insert into place_alerts (user_id, place_id, category_id, radius_m) values (auth.uid(), p_place, p_category, p_radius)
    on conflict (place_id, category_id) do update set radius_m = excluded.radius_m;
  else
    delete from place_alerts where user_id = auth.uid() and place_id = p_place and category_id = p_category;
  end if;
end $$;
revoke all on function public.set_place_alert(uuid, uuid, integer, boolean) from public, anon;
grant execute on function public.set_place_alert(uuid, uuid, integer, boolean) to authenticated;

-- Distance in metres between two points on the earth (haversine), so the alert needs no map extension.
create function app.metres_apart(lat1 double precision, lng1 double precision, lat2 double precision, lng2 double precision) returns double precision
language sql immutable set search_path = public as $$
  select 12742000 * asin(least(1, sqrt(power(sin(radians(lat2 - lat1) / 2), 2) + cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2))))
$$;
revoke all on function app.metres_apart(double precision, double precision, double precision, double precision) from public, anon, authenticated;

-- A provider who becomes approved and published in the customer's franchise, in that category and inside the distance, is announced once.
create function app.notify_place_alerts() returns trigger language plpgsql security definer set search_path = public as $$
declare a record;
begin
  if new.approved and new.published and not (old.approved and old.published) and new.lat is not null and new.lng is not null and new.category_id is not null then
    for a in
      select distinct on (al.user_id) al.user_id, sp.label
      from place_alerts al
      join saved_places sp on sp.id = al.place_id
      join profiles pr on pr.id = al.user_id
      where al.category_id = new.category_id and pr.franchise_id = new.franchise_id and al.user_id <> new.id
        and app.metres_apart(sp.lat, sp.lng, new.lat, new.lng) <= al.radius_m
      order by al.user_id, sp.label
    loop
      if not exists (select 1 from place_alert_log where user_id = a.user_id and sent_at > now() - interval '24 hours') then
        delete from place_alert_log where user_id = a.user_id and sent_at < now() - interval '3 days';
        insert into place_alert_log (user_id) values (a.user_id);
        perform app.queue_push(a.user_id, 'A new provider opened near ' || a.label, new.shop_name, 'มีผู้ให้บริการใหม่ใกล้ ' || a.label, new.shop_name, jsonb_build_object('kind', 'alerts', 'vendorId', new.id));
      end if;
    end loop;
  end if;
  return new;
end $$;
revoke all on function app.notify_place_alerts() from public, anon, authenticated;
create trigger vendors_notify_place_alerts after update of approved, published on vendors for each row execute function app.notify_place_alerts();
