-- Road route (Release 1, order page): the Customer's order page can show a route along the roads and a road arrival time while the Vendor is On my way.
-- Plan lines: MASTER_PLAN line 306 (Google Maps Platform, Routes API for arrival times), line 202 (live arrival time after On my way), line 442 (a road route was not built).
-- Names approved by the user's "go" 2026-12-17: "Road route", "Show road route on order page".
-- The Edge Function route-eta calls public.road_route_check() as the signed-in Customer; it never uses the service_role key. Nothing about positions is stored, only a count per person per day.

-- The Master's switch and daily limit, per Country (Country settings). Off by default because each request costs money.
alter table countries
  add column road_route_enabled boolean not null default false,
  add column road_route_limit integer not null default 200 check (road_route_limit between 1 and 2000);

create table road_route_usage (
  user_id uuid not null references profiles(id) on delete cascade,
  day date not null,
  n integer not null default 0,
  primary key (user_id, day)
);
alter table road_route_usage enable row level security; -- closed: no policy, only road_route_check() writes it

-- Asks permission for one road route request. Only the Customer who owns the order, only while it is On my way, only when the Country's switch is on and the daily limit is not reached.
-- The answer is the Vendor's live position (the Customer may already read it through RLS), so the Edge Function does not need extra rights.
create function public.road_route_check(p_order uuid) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  uid uuid := auth.uid();
  o orders;
  f franchises;
  c countries;
  loc vendor_live_location;
  d date;
  used integer;
begin
  if uid is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order and customer_id = uid;
  if o.id is null then return jsonb_build_object('allowed', false, 'reason', 'not_found'); end if;
  if o.status <> 'on_the_way' then return jsonb_build_object('allowed', false, 'reason', 'not_on_the_way'); end if;
  select * into c from app.country_for(o.franchise_id);
  if c.id is null or not c.road_route_enabled then return jsonb_build_object('allowed', false, 'reason', 'switched_off'); end if;
  select * into loc from vendor_live_location where order_id = o.id;
  if loc.order_id is null then return jsonb_build_object('allowed', false, 'reason', 'no_position'); end if;
  select * into f from franchises where id = o.franchise_id;
  d := (now() at time zone coalesce(f.timezone, c.time_zone))::date; -- the day counts in the territory's time zone
  insert into road_route_usage as u (user_id, day, n) values (uid, d, 1)
    on conflict (user_id, day) do update set n = u.n + 1 where u.n < c.road_route_limit
    returning n into used;
  if used is null then return jsonb_build_object('allowed', false, 'reason', 'limit_reached'); end if;
  return jsonb_build_object('allowed', true, 'vendor_lat', loc.lat, 'vendor_lng', loc.lng);
end $$;
revoke execute on function public.road_route_check(uuid) from public, anon;
grant execute on function public.road_route_check(uuid) to authenticated;
