-- A visitor's offers follow the Country they picked (Country button, 0117). Before, a visitor always got the first Country's Offer cards, Service badges,
-- Offer tags and Sponsored vendors. A signed-in person cannot use this to look into another Country (app.person_country ignores the value for them).
-- Offer cards also say which service the offer belongs to, for the picture of an offer without a photo.
drop function public.offer_cards(double precision, double precision, integer);
create function public.offer_cards(p_lat double precision default null, p_lng double precision default null, p_limit integer default null, p_country uuid default null) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare c countries; cap integer;
begin
  select * into c from countries where id = app.person_country(p_country);
  if c.id is null or not c.offer_cards_enabled then return '[]'::jsonb; end if;
  cap := least(coalesce(p_limit, c.offer_cards_limit), c.offer_cards_limit);
  return coalesce((select jsonb_agg(to_jsonb(r) order by r.distance_m nulls last, r.discount_percent desc, r.offer_id) from (
    select * from (
      select d.offer_id, d.vendor_id, d.category_id, d.shop_name, d.title, d.price_minor, d.discount_price_minor, d.discount_ends_on, d.photo_path, d.discount_percent,
             (select f.currency from offers f where f.id = d.offer_id) as currency,
             case when p_lat is null or p_lng is null or d.lat is null or d.lng is null then null
                  else round((2 * 6371000 * asin(sqrt(least(1, power(sin(radians(d.lat - p_lat) / 2), 2) + cos(radians(p_lat)) * cos(radians(d.lat)) * power(sin(radians(d.lng - p_lng) / 2), 2)))))::numeric) end as distance_m
      from app.live_discounts d where d.country_id = c.id) q
    order by q.distance_m nulls last, q.discount_percent desc, q.offer_id limit cap) r), '[]'::jsonb);
end $$;

drop function public.category_offer_percents();
create function public.category_offer_percents(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('category_id', x.category_id, 'percent', x.p) order by x.category_id), '[]'::jsonb)
  from (select d.category_id, max(d.discount_percent) as p from app.live_discounts d
        where d.country_id = app.person_country(p_country) and d.category_id is not null group by d.category_id) x
$$;

drop function public.vendor_offer_percents();
create function public.vendor_offer_percents(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('vendor_id', x.vendor_id, 'percent', x.p) order by x.vendor_id), '[]'::jsonb)
  from (select d.vendor_id, max(d.discount_percent) as p from app.live_discounts d
        where d.country_id = app.person_country(p_country) group by d.vendor_id) x
$$;

drop function public.search_ranks();
create function public.search_ranks(p_country uuid default null) returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', (p.vendor_id is not null or fp.vendor_id is not null), 'top_rated', t.vendor_id is not null,
    'sponsored', sp.vendor_id is not null, 'distance_points', (select distance_points_per_km from ranking_settings))), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
  left join franchise_pins fp on fp.vendor_id = sc.vendor_id and fp.franchise_id = app.my_franchise()
  left join sponsored_vendors sp on sp.vendor_id = sc.vendor_id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
    and (sp.country_id is null or sp.country_id = app.person_country(p_country))
$$;

revoke all on function public.offer_cards(double precision, double precision, integer, uuid), public.category_offer_percents(uuid), public.vendor_offer_percents(uuid), public.search_ranks(uuid) from public;
grant execute on function public.offer_cards(double precision, double precision, integer, uuid), public.category_offer_percents(uuid), public.vendor_offer_percents(uuid), public.search_ranks(uuid) to anon, authenticated;
