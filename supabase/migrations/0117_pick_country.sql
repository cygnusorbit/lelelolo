-- The Country button on the customer Home (approved 2026-12-31): a customer may pick any Country the platform works in, and the whole app follows (banner,
-- currency, colours, offers and vendors), because all of these already come from the customer's territory. Picking moves the customer to a territory of
-- that Country; the pick then wins over the phone's position until they change it. An open order or request must be finished first: it belongs to its territory.
-- A visitor who is not signed in has no territory, so their app sends the Country they picked.
alter table profiles add column country_picked boolean not null default false;

-- The Country of this person: their territory's; for a visitor the one their app sends; otherwise the first Country.
create function app.person_country(p_country uuid) returns uuid language sql stable security definer set search_path = public as $$
  select (app.country_for(f.fid)).id from (select app.my_franchise() as fid) f where f.fid is not null
  union all
  select coalesce((select c.id from countries c where c.id = p_country), (app.country_for(null)).id) where app.my_franchise() is null
  limit 1
$$;

-- The Countries a customer can pick: those with a territory. The middle of the territory (or of its published vendors) is where Look Around starts there.
create function public.app_countries()
returns table (id uuid, code text, name text, currency text, lat double precision, lng double precision, mine boolean)
language sql stable security definer set search_path = public as $$
  select c.id, c.code::text, c.name_en, c.currency::text, coalesce(t.lat, v.lat), coalesce(t.lng, v.lng), c.id = app.person_country(null)
  from countries c
  cross join lateral (select f.id, f.territory from franchises f where f.country_id = c.id and not f.is_master order by f.created_at, f.id limit 1) f
  left join lateral (select avg((p ->> 0)::double precision) as lat, avg((p ->> 1)::double precision) as lng from jsonb_array_elements(f.territory) p) t on true
  left join lateral (select avg(x.lat) as lat, avg(x.lng) as lng from vendors x where x.franchise_id = f.id and x.published and x.approved) v on true
  order by c.name_en
$$;

create function public.set_my_country(p_country uuid) returns jsonb language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; target uuid;
begin
  select * into me from profiles where id = caller;
  if me.id is null then raise exception 'sign in first'; end if;
  if me.role <> 'customer' then raise exception 'only a customer can pick a country'; end if;
  select f.id into target from franchises f where f.country_id = p_country and not f.is_master order by (f.id = me.franchise_id) desc, f.created_at, f.id limit 1;
  if target is null then raise exception 'country not found'; end if;
  if target is distinct from me.franchise_id and (
       exists (select 1 from orders o where o.customer_id = caller and o.status not in ('done', 'cancelled'))
    or exists (select 1 from service_requests r where r.customer_id = caller and r.status = 'open' and now() < r.expires_at)) then
    return jsonb_build_object('changed', false, 'blocked', true);
  end if;
  update profiles set franchise_id = target, country_picked = true where id = caller;
  return jsonb_build_object('changed', target is distinct from me.franchise_id, 'blocked', false);
end $$;

-- The phone's position still chooses the territory, but no longer takes a person out of the Country they picked.
create or replace function public.route_me(p_lat double precision, p_lng double precision) returns jsonb
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; target uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  if p_lat is null or p_lng is null or p_lat not between -90 and 90 or p_lng not between -180 and 180 then raise exception 'invalid location'; end if;
  select * into me from profiles where id = caller;
  if me.id is null then raise exception 'sign in first'; end if;
  target := app.franchise_for_point(p_lat, p_lng);
  if target is null then return jsonb_build_object('changed', false, 'blocked', false, 'outside', true, 'franchise_id', me.franchise_id); end if;
  if me.role <> 'customer' or target is not distinct from me.franchise_id
     or (me.country_picked and (app.country_for(target)).id is distinct from (app.country_for(me.franchise_id)).id) then
    return jsonb_build_object('changed', false, 'blocked', false, 'outside', false, 'franchise_id', me.franchise_id);
  end if;
  if exists (select 1 from orders o where o.customer_id = caller and o.status in ('requested', 'accepted', 'on_the_way', 'arrived', 'started'))
     or exists (select 1 from service_requests r where r.customer_id = caller and r.status = 'open' and now() < r.expires_at) then
    return jsonb_build_object('changed', false, 'blocked', true, 'outside', false, 'franchise_id', me.franchise_id);
  end if;
  update profiles set franchise_id = target where id = caller;
  return jsonb_build_object('changed', true, 'blocked', false, 'outside', false, 'franchise_id', target);
end $$;

-- What a visitor's app reads now takes the Country they picked. The name and the old way of calling (no value) stay the same.
drop function public.my_country_settings();
create function public.my_country_settings(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('code', c.code, 'currency', c.currency, 'language', c.default_language,
    'time_zone', coalesce((select f.timezone from franchises f where f.id = app.my_franchise()), c.time_zone),
    'phone_code', c.phone_code, 'date_format', c.date_format, 'distance_unit', c.distance_unit)
  from countries c where c.id = app.person_country(p_country)
$$;
revoke all on function public.my_country_settings(uuid) from public;
grant execute on function public.my_country_settings(uuid) to anon, authenticated;

-- Banner background: the colour around a Hero banner's picture, so the picture runs into the page. null = the apps' own.
alter table home_promos add column background_color text check (background_color is null or app.is_hex_color(background_color));
create function public.set_promo_background(p_promo uuid, p_color text) returns void language plpgsql security definer set search_path = public as $$
declare v_fid uuid; c text := upper(trim(p_color));
begin
  select franchise_id into v_fid from home_promos where id = p_promo;
  if not found then raise exception 'promo not found'; end if;
  if not app.can_edit_promo(v_fid) then raise exception 'not allowed'; end if;
  if c is not null and not app.is_hex_color(c) then raise exception 'every colour must be a hex value like #0B4F63'; end if;
  update home_promos set background_color = c, updated_by = auth.uid() where id = p_promo;
end $$;

-- A visitor sees the promos for everyone and those of their Country (before, a Country's promos never reached a visitor).
drop function public.my_home_promos();
create function public.my_home_promos(p_country uuid default null) returns setof home_promos
language sql stable security definer set search_path = public as $$
  select * from home_promos
  where active and starts_at <= now() and (ends_at is null or ends_at > now())
    and ((franchise_id is null and country_id is null) or franchise_id = app.my_franchise() or country_id = app.person_country(p_country))
  order by sort_order, created_at
$$;
revoke all on function public.my_home_promos(uuid) from public;
grant execute on function public.my_home_promos(uuid) to anon, authenticated;

-- A visitor also gets their Country's colours.
create function public.get_country_appearance(p_country uuid)
returns table (primary_color text, primary_text text, background text, surface text, border text, text_color text, text_muted text)
language sql stable security definer set search_path = public as $$
  select x.primary_color, x.primary_text, x.background, x.surface, x.border, x.text_color, x.text_muted from (
    select c.primary_color, c.primary_text, c.background, c.surface, c.border, c.text_color, c.text_muted, 1 as rank from country_appearance c where c.country_id = p_country
    union all
    select a.primary_color, a.primary_text, a.background, a.surface, a.border, a.text_color, a.text_muted, 2 from app_appearance a where a.franchise_id is null
  ) x order by x.rank limit 1
$$;
revoke all on function public.get_country_appearance(uuid) from public;
grant execute on function public.get_country_appearance(uuid) to anon, authenticated;

revoke all on function app.person_country(uuid) from public;
revoke all on function public.app_countries() from public;
grant execute on function public.app_countries() to anon, authenticated;
revoke all on function public.set_my_country(uuid) from public, anon;
grant execute on function public.set_my_country(uuid) to authenticated;
revoke all on function public.set_promo_background(uuid, text) from public, anon;
grant execute on function public.set_promo_background(uuid, text) to authenticated;
