-- 0024 (Phase 19): franchise territory, routing and brand.
-- 1) Territory: the Master draws each franchise's area as a polygon (a list of [lat, lng] points). Two territories may share a border but not overlap.
-- 2) Routing: a customer who opens the app sends a rounded position once (never stored) and is moved to the franchise that covers it, unless they have an
--    active order or open request. A provider whose shop is not approved yet and has no history is moved when the shop location is saved. People outside every
--    territory stay where they are. New sign-ups still start in the first franchise; the first position fixes that.
-- 3) Brand: display name, logo, web subdomain (saved for later, no pages yet), LINE Official Account handle and invite templates (used by Phase 20).
--    The Master sets plan, subdomain and territory. Franchise staff set the rest, and only while the franchise is White-label.
-- 4) get_brand(): what the apps show ("<name>, powered by lelelolo") for people in a White-label franchise.
-- Apps and the website change these columns only through the functions below.

alter table franchises
  add column display_name text check (display_name is null or char_length(display_name) between 1 and 60),
  add column logo_path text check (logo_path is null or char_length(logo_path) <= 200),
  add column subdomain text check (subdomain is null or (subdomain ~ '^[a-z0-9][a-z0-9-]{1,28}[a-z0-9]$' and subdomain not in ('www', 'app', 'api', 'admin', 'mail', 'support', 'help', 'static', 'cdn', 'staging', 'test'))),
  add column line_handle text check (line_handle is null or line_handle ~ '^[A-Za-z0-9._-]{3,40}$'),
  add column invite_template_en text check (invite_template_en is null or char_length(invite_template_en) <= 400),
  add column invite_template_th text check (invite_template_th is null or char_length(invite_template_th) <= 400),
  add column territory jsonb check (territory is null or (jsonb_typeof(territory) = 'array' and jsonb_array_length(territory) between 3 and 200)),
  add column territory_updated_at timestamptz;
create unique index franchises_subdomain_key on franchises (subdomain) where subdomain is not null;

-- ===== Geometry helpers on [lat, lng] rings (plain SQL so they run in the test database too) =====
-- Cross product of (b - a) and (c - a), with x = lng and y = lat.
create function app.cross3(alat double precision, alng double precision, blat double precision, blng double precision, clat double precision, clng double precision) returns double precision
language sql immutable as $$ select (blng - alng) * (clat - alat) - (blat - alat) * (clng - alng) $$;

-- True when segments a-b and c-d cross each other strictly (touching at an end does not count).
create function app.segments_cross(alat double precision, alng double precision, blat double precision, blng double precision, clat double precision, clng double precision, dlat double precision, dlng double precision) returns boolean
language sql immutable as $$
  select (app.cross3(alat, alng, blat, blng, clat, clng) * app.cross3(alat, alng, blat, blng, dlat, dlng) < 0)
     and (app.cross3(clat, clng, dlat, dlng, alat, alng) * app.cross3(clat, clng, dlat, dlng, blat, blng) < 0)
$$;

-- True when the point lies on the segment a-b (within a hair).
create function app.on_segment(plat double precision, plng double precision, alat double precision, alng double precision, blat double precision, blng double precision) returns boolean
language sql immutable as $$
  select abs(app.cross3(alat, alng, blat, blng, plat, plng)) < 1e-12
     and plat between least(alat, blat) - 1e-12 and greatest(alat, blat) + 1e-12
     and plng between least(alng, blng) - 1e-12 and greatest(alng, blng) + 1e-12
$$;

-- 1 = inside, 0 = on the border, -1 = outside (ray casting).
create function app.point_in_ring(p_lat double precision, p_lng double precision, p_ring jsonb) returns integer
language plpgsql immutable as $$
declare n integer := jsonb_array_length(p_ring); i integer; j integer; inside boolean := false;
  ilat double precision; ilng double precision; jlat double precision; jlng double precision;
begin
  for i in 0 .. n - 1 loop
    j := (i + 1) % n;
    ilat := (p_ring -> i ->> 0)::double precision; ilng := (p_ring -> i ->> 1)::double precision;
    jlat := (p_ring -> j ->> 0)::double precision; jlng := (p_ring -> j ->> 1)::double precision;
    if app.on_segment(p_lat, p_lng, ilat, ilng, jlat, jlng) then return 0; end if;
    if ((ilat > p_lat) <> (jlat > p_lat)) and (p_lng < (jlng - ilng) * (p_lat - ilat) / (jlat - ilat) + ilng) then inside := not inside; end if;
  end loop;
  return case when inside then 1 else -1 end;
end $$;

-- Why a ring cannot be a territory, or null when it can. The closing point (a repeat of the first) is dropped by the caller.
create function app.ring_problem(p_ring jsonb) returns text language plpgsql immutable as $$
declare n integer; i integer; j integer; k integer; area double precision := 0;
  alat double precision; alng double precision; blat double precision; blng double precision; clat double precision; clng double precision; dlat double precision; dlng double precision;
begin
  if p_ring is null or jsonb_typeof(p_ring) <> 'array' then return 'a territory is a list of points'; end if;
  n := jsonb_array_length(p_ring);
  if n < 3 or n > 200 then return 'a territory needs 3 to 200 points'; end if;
  for i in 0 .. n - 1 loop
    if jsonb_typeof(p_ring -> i) <> 'array' or jsonb_array_length(p_ring -> i) <> 2
       or jsonb_typeof(p_ring -> i -> 0) <> 'number' or jsonb_typeof(p_ring -> i -> 1) <> 'number' then return 'every point needs a latitude and a longitude'; end if;
    if (p_ring -> i ->> 0)::double precision not between -90 and 90 or (p_ring -> i ->> 1)::double precision not between -180 and 180 then return 'a point is outside the map'; end if;
  end loop;
  for i in 0 .. n - 1 loop
    j := (i + 1) % n;
    alat := (p_ring -> i ->> 0)::double precision; alng := (p_ring -> i ->> 1)::double precision;
    blat := (p_ring -> j ->> 0)::double precision; blng := (p_ring -> j ->> 1)::double precision;
    if alat = blat and alng = blng then return 'two points in a row are the same'; end if;
    area := area + (alng * blat - blng * alat);
  end loop;
  for i in 0 .. n - 1 loop
    for k in i + 2 .. n - 1 loop
      continue when i = 0 and k = n - 1; -- the first and last edges share a point
      j := (i + 1) % n;
      alat := (p_ring -> i ->> 0)::double precision; alng := (p_ring -> i ->> 1)::double precision;
      blat := (p_ring -> j ->> 0)::double precision; blng := (p_ring -> j ->> 1)::double precision;
      clat := (p_ring -> k ->> 0)::double precision; clng := (p_ring -> k ->> 1)::double precision;
      dlat := (p_ring -> ((k + 1) % n) ->> 0)::double precision; dlng := (p_ring -> ((k + 1) % n) ->> 1)::double precision;
      if app.segments_cross(alat, alng, blat, blng, clat, clng, dlat, dlng) then return 'the border crosses itself'; end if;
    end loop;
  end loop;
  if abs(area) / 2 < 1e-8 then return 'the territory is too small or the points lie on a line'; end if;
  return null;
end $$;

-- True when the two rings overlap: edges cross, a point of one is inside the other, or they are the same shape. Sharing a border is fine.
create function app.rings_overlap(p_a jsonb, p_b jsonb) returns boolean language plpgsql immutable as $$
declare na integer := jsonb_array_length(p_a); nb integer := jsonb_array_length(p_b); i integer; k integer;
  alat double precision; alng double precision; blat double precision; blng double precision; clat double precision; clng double precision; dlat double precision; dlng double precision;
  same boolean;
begin
  for i in 0 .. na - 1 loop
    alat := (p_a -> i ->> 0)::double precision; alng := (p_a -> i ->> 1)::double precision;
    blat := (p_a -> ((i + 1) % na) ->> 0)::double precision; blng := (p_a -> ((i + 1) % na) ->> 1)::double precision;
    for k in 0 .. nb - 1 loop
      clat := (p_b -> k ->> 0)::double precision; clng := (p_b -> k ->> 1)::double precision;
      dlat := (p_b -> ((k + 1) % nb) ->> 0)::double precision; dlng := (p_b -> ((k + 1) % nb) ->> 1)::double precision;
      if app.segments_cross(alat, alng, blat, blng, clat, clng, dlat, dlng) then return true; end if;
    end loop;
    -- a corner or the middle of an edge strictly inside the other shape
    if app.point_in_ring(alat, alng, p_b) = 1 or app.point_in_ring((alat + blat) / 2, (alng + blng) / 2, p_b) = 1 then return true; end if;
  end loop;
  for k in 0 .. nb - 1 loop
    clat := (p_b -> k ->> 0)::double precision; clng := (p_b -> k ->> 1)::double precision;
    dlat := (p_b -> ((k + 1) % nb) ->> 0)::double precision; dlng := (p_b -> ((k + 1) % nb) ->> 1)::double precision;
    if app.point_in_ring(clat, clng, p_a) = 1 or app.point_in_ring((clat + dlat) / 2, (clng + dlng) / 2, p_a) = 1 then return true; end if;
  end loop;
  -- the same shape (every corner of one is a corner of the other)
  if na = nb then
    same := true;
    for i in 0 .. na - 1 loop
      if not exists (select 1 from jsonb_array_elements(p_b) e where (e ->> 0)::double precision = (p_a -> i ->> 0)::double precision and (e ->> 1)::double precision = (p_a -> i ->> 1)::double precision) then same := false; exit; end if;
    end loop;
    if same then return true; end if;
  end if;
  return false;
end $$;

-- The franchise whose territory contains the point, or null.
create function app.franchise_for_point(p_lat double precision, p_lng double precision) returns uuid
language sql stable security definer set search_path = public as $$
  select f.id from franchises f where not f.is_master and f.territory is not null and app.point_in_ring(p_lat, p_lng, f.territory) >= 0 order by f.created_at limit 1
$$;

-- ===== Master: territory, plan and subdomain =====
create function public.set_franchise_territory(p_franchise uuid, p_ring jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare ring jsonb := p_ring; problem text; other record;
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if ring is not null and jsonb_typeof(ring) = 'array' and jsonb_array_length(ring) > 3 and ring -> 0 = ring -> (jsonb_array_length(ring) - 1) then
    ring := ring - (jsonb_array_length(ring) - 1); -- a closing point that repeats the first is not needed
  end if;
  if ring is not null then
    problem := app.ring_problem(ring);
    if problem is not null then raise exception 'territory: %', problem; end if;
    for other in select id, name, territory from franchises where id <> p_franchise and territory is not null loop
      if app.rings_overlap(ring, other.territory) then raise exception 'territory overlaps the territory of %', other.name; end if;
    end loop;
  end if;
  update franchises set territory = ring, territory_updated_at = now() where id = p_franchise;
end $$;

create function public.set_franchise_plan(p_franchise uuid, p_plan app.franchise_plan, p_subdomain text) returns void
language plpgsql security definer set search_path = public as $$
declare sub text := nullif(lower(btrim(coalesce(p_subdomain, ''))), '');
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if sub is not null and (sub !~ '^[a-z0-9][a-z0-9-]{1,28}[a-z0-9]$' or sub in ('www', 'app', 'api', 'admin', 'mail', 'support', 'help', 'static', 'cdn', 'staging', 'test')) then raise exception 'web address is not allowed'; end if;
  begin
    update franchises set plan = p_plan, subdomain = sub where id = p_franchise;
  exception when unique_violation then raise exception 'web address is already used';
  end;
end $$;

-- ===== Brand: the Master, or the franchise's own staff while it is White-label =====
create function app.can_edit_brand(p_franchise uuid) returns boolean language sql stable security definer set search_path = public as $$
  select app.is_master() or (app.is_staff_of(p_franchise) and app.white_label(p_franchise))
$$;
revoke all on function app.can_edit_brand(uuid) from public, anon;
grant execute on function app.can_edit_brand(uuid) to authenticated;

create function public.set_franchise_brand(p_franchise uuid, p_display_name text, p_line_handle text, p_invite_en text, p_invite_th text) returns void
language plpgsql security definer set search_path = public as $$
declare v_name text := nullif(btrim(coalesce(p_display_name, '')), ''); v_line text := nullif(regexp_replace(btrim(coalesce(p_line_handle, '')), '^@', ''), '');
  v_en text := nullif(btrim(coalesce(p_invite_en, '')), ''); v_th text := nullif(btrim(coalesce(p_invite_th, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if not app.can_edit_brand(p_franchise) then raise exception 'not allowed'; end if;
  if v_name is not null and char_length(v_name) > 60 then raise exception 'display name is too long'; end if;
  if v_line is not null and v_line !~ '^[A-Za-z0-9._-]{3,40}$' then raise exception 'LINE account looks wrong'; end if;
  if (v_en is not null and char_length(v_en) > 400) or (v_th is not null and char_length(v_th) > 400) then raise exception 'invite message is too long'; end if;
  update franchises set display_name = v_name, line_handle = v_line, invite_template_en = v_en, invite_template_th = v_th where id = p_franchise;
end $$;

create function public.set_franchise_logo(p_franchise uuid, p_path text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if not app.can_edit_brand(p_franchise) then raise exception 'not allowed'; end if;
  if p_path is not null and (p_path !~ '^[0-9a-f-]{36}/[A-Za-z0-9._-]{1,100}$' or split_part(p_path, '/', 1) <> p_franchise::text) then raise exception 'logo path is not allowed'; end if;
  update franchises set logo_path = p_path where id = p_franchise;
end $$;

-- What the apps show for the caller's franchise. A Standard franchise shows the platform's own brand, so nothing is returned for it.
create function public.get_brand()
returns table (franchise_id uuid, display_name text, logo_path text, line_handle text)
language sql stable security definer set search_path = public as $$
  select f.id, f.display_name, f.logo_path, f.line_handle from franchises f
  where f.id = app.my_franchise() and f.plan = 'white_label' and not f.is_master
$$;

-- ===== Routing =====
-- A customer's rounded position decides the franchise. The position itself is not stored.
create function public.route_me(p_lat double precision, p_lng double precision) returns jsonb
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; target uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  if p_lat is null or p_lng is null or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  select * into me from profiles where id = caller;
  if me.id is null then raise exception 'sign in first'; end if;
  target := app.franchise_for_point(p_lat, p_lng);
  if target is null then return jsonb_build_object('changed', false, 'blocked', false, 'outside', true, 'franchise_id', me.franchise_id); end if;
  if me.role <> 'customer' or target is not distinct from me.franchise_id then
    return jsonb_build_object('changed', false, 'blocked', false, 'outside', false, 'franchise_id', me.franchise_id);
  end if;
  if exists (select 1 from orders o where o.customer_id = caller and o.status in ('requested', 'accepted', 'on_the_way', 'arrived', 'started'))
     or exists (select 1 from service_requests r where r.customer_id = caller and r.status = 'open' and now() < r.expires_at) then
    return jsonb_build_object('changed', false, 'blocked', true, 'outside', false, 'franchise_id', me.franchise_id);
  end if;
  update profiles set franchise_id = target where id = caller;
  return jsonb_build_object('changed', true, 'blocked', false, 'outside', false, 'franchise_id', target);
end $$;

-- A provider whose shop is not approved yet and has no history moves to the franchise that covers the shop location when it is saved.
-- Named so it runs after vendors_rules (which forbids a provider changing their own franchise).
create function app.route_vendor_by_location() returns trigger language plpgsql security definer set search_path = public as $$
declare target uuid;
begin
  if new.lat is null or new.lng is null or (new.lat is not distinct from old.lat and new.lng is not distinct from old.lng) then return new; end if;
  if new.approval_status = 'approved' or new.approved or new.published then return new; end if;
  if exists (select 1 from orders where vendor_id = new.id) or exists (select 1 from request_offers where vendor_id = new.id)
     or exists (select 1 from reviews where vendor_id = new.id) or exists (select 1 from vendor_strikes where vendor_id = new.id)
     or exists (select 1 from customer_ratings where vendor_id = new.id) then return new; end if;
  target := app.franchise_for_point(new.lat, new.lng);
  if target is null or target = new.franchise_id then return new; end if;
  new.franchise_id := target;
  update profiles set franchise_id = target where id = new.id;
  update offers set franchise_id = target where vendor_id = new.id;
  update shop_sections set franchise_id = target where vendor_id = new.id;
  update vendor_coupons set franchise_id = target where vendor_id = new.id;
  return new;
end $$;
revoke all on function app.route_vendor_by_location() from public, anon, authenticated;
create trigger vendors_z_route before update of lat, lng on vendors for each row execute function app.route_vendor_by_location();

-- The provider's own update policy compared the new franchise with the stored one, which would refuse this move. A provider still cannot choose a franchise:
-- franchise_id is not a column they may update (0005 grant) and vendors_rules refuses the change; only the trigger above sets it.
drop policy vendors_update_own on vendors;
create policy vendors_update_own on vendors for update to authenticated
  using (id = auth.uid())
  with check (id = auth.uid() and approved = (select approved from vendors where id = auth.uid()));

-- ===== Storage: public franchise logos, written only by the Master or the franchise's own staff (White-label) inside <franchise id>/ =====
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('franchise-logos', 'franchise-logos', true) on conflict (id) do nothing;
    execute $p$create policy franchise_logos_read on storage.objects for select to anon, authenticated using (bucket_id = 'franchise-logos')$p$;
    execute $p$create policy franchise_logos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'franchise-logos' and case when app.is_uuid_text((storage.foldername(name))[1]) then app.can_edit_brand(((storage.foldername(name))[1])::uuid) else false end)$p$;
    execute $p$create policy franchise_logos_update on storage.objects for update to authenticated
      using (bucket_id = 'franchise-logos' and case when app.is_uuid_text((storage.foldername(name))[1]) then app.can_edit_brand(((storage.foldername(name))[1])::uuid) else false end)$p$;
    execute $p$create policy franchise_logos_delete on storage.objects for delete to authenticated
      using (bucket_id = 'franchise-logos' and case when app.is_uuid_text((storage.foldername(name))[1]) then app.can_edit_brand(((storage.foldername(name))[1])::uuid) else false end)$p$;
  end if;
end $$;

-- ===== Grants =====
revoke all on function public.set_franchise_territory(uuid, jsonb) from public, anon;
revoke all on function public.set_franchise_plan(uuid, app.franchise_plan, text) from public, anon;
revoke all on function public.set_franchise_brand(uuid, text, text, text, text) from public, anon;
revoke all on function public.set_franchise_logo(uuid, text) from public, anon;
revoke all on function public.get_brand() from public, anon;
revoke all on function public.route_me(double precision, double precision) from public, anon;
grant execute on function public.set_franchise_territory(uuid, jsonb) to authenticated;
grant execute on function public.set_franchise_plan(uuid, app.franchise_plan, text) to authenticated;
grant execute on function public.set_franchise_brand(uuid, text, text, text, text) to authenticated;
grant execute on function public.set_franchise_logo(uuid, text) to authenticated;
grant execute on function public.get_brand() to authenticated;
grant execute on function public.route_me(double precision, double precision) to authenticated;
revoke all on function app.franchise_for_point(double precision, double precision) from public, anon, authenticated;
revoke all on function app.ring_problem(jsonb), app.rings_overlap(jsonb, jsonb), app.point_in_ring(double precision, double precision, jsonb) from public, anon, authenticated;
revoke all on function app.cross3(double precision, double precision, double precision, double precision, double precision, double precision) from public, anon, authenticated;
revoke all on function app.segments_cross(double precision, double precision, double precision, double precision, double precision, double precision, double precision, double precision) from public, anon, authenticated;
revoke all on function app.on_segment(double precision, double precision, double precision, double precision, double precision, double precision) from public, anon, authenticated;

-- Pin the search path of the pure geometry helpers too (the database linter flags any function without one).
alter function app.cross3(double precision, double precision, double precision, double precision, double precision, double precision) set search_path = public;
alter function app.segments_cross(double precision, double precision, double precision, double precision, double precision, double precision, double precision, double precision) set search_path = public;
alter function app.on_segment(double precision, double precision, double precision, double precision, double precision, double precision) set search_path = public;
alter function app.point_in_ring(double precision, double precision, jsonb) set search_path = public;
alter function app.ring_problem(jsonb) set search_path = public;
alter function app.rings_overlap(jsonb, jsonb) set search_path = public;
