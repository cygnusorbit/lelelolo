-- NOT covered by automated tests (the test engine has no PostGIS). Verify with `supabase start` on a machine with Docker.
create extension if not exists postgis;

alter table vendors add column if not exists geog geography(Point, 4326)
  generated always as (case when lat is null or lng is null then null else st_setsrid(st_makepoint(lng, lat), 4326)::geography end) stored;
create index if not exists vendors_geog_idx on vendors using gist (geog);

-- Look Around: online, published vendors within a radius. SECURITY INVOKER so RLS still hides everyone else.
-- The searcher's location is a parameter only; it is never stored (anti-goal).
create or replace function nearby_vendors(search_lat double precision, search_lng double precision, radius_m integer, category_ids uuid[] default null)
returns table (id uuid, shop_name text, category_id uuid, distance_m double precision)
language sql stable security invoker as $$
  select v.id, v.shop_name, v.category_id,
         st_distance(v.geog, st_setsrid(st_makepoint(search_lng, search_lat), 4326)::geography) as distance_m
  from vendors v
  where v.geog is not null
    and st_dwithin(v.geog, st_setsrid(st_makepoint(search_lng, search_lat), 4326)::geography, radius_m)
    and (category_ids is null or v.category_id = any(category_ids))
  order by distance_m
$$;

-- Live counts per category for the chips, e.g. "Plumbing (12)": counts only online, published vendors.
create or replace function category_counts(search_lat double precision, search_lng double precision, radius_m integer)
returns table (category_id uuid, vendor_count bigint)
language sql stable security invoker as $$
  select v.category_id, count(*) from vendors v
  where v.geog is not null and v.category_id is not null
    and st_dwithin(v.geog, st_setsrid(st_makepoint(search_lng, search_lat), 4326)::geography, radius_m)
  group by v.category_id
$$;
