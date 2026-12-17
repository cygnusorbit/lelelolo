-- Offer cards (Release 1.5, Home): a row of services that have a live Discount price near the Customer, and the percent for the Offer tag on Vendor cards.
-- Plan lines: MASTER_PLAN "Offer cards" (approved 2026-12-16) and "Offer tag on Vendor cards" (Not built yet list). Reads the real discounts of migration 0073; no promo needed.

-- The Master's switch and limit, per Country (Country settings). Off hides the Home row for everyone in that Country.
alter table countries
  add column offer_cards_enabled boolean not null default true,
  add column offer_cards_limit integer not null default 10 check (offer_cards_limit between 1 and 30);

-- The Home widget list gets "offer_cards" right after "promos" (keep in step with CUSTOMER_WIDGETS in packages/types/src/appearance.ts).
create or replace function app.default_home_widgets(p_app text) returns table (widget_key text, sort_order integer)
language sql immutable set search_path = public as $$
  select t.k, (t.o * 10)::integer
  from unnest(case p_app
    when 'customer' then array['wallet', 'services', 'promos', 'offer_cards', 'notification_prompt', 'request_now', 'promo_invite', 'nearby', 'map_preview', 'coins', 'recent_orders']
    when 'vendor' then array['today', 'new_requests', 'upcoming_orders', 'rating', 'coins']
    else array[]::text[] end) with ordinality as t(k, o)
$$;

-- Lists saved before this migration (the Master's and each franchise's own) get the widget switched on, right after the promos
-- (or after the services when the list has no promos), just before the notification prompt that sits 5 after them.
insert into home_widgets (app, widget_key, franchise_id, enabled, sort_order)
  select 'customer', 'offer_cards', l.franchise_id, true, coalesce(l.promos_sort, l.services_sort, 0) + 2
  from (select franchise_id,
               min(sort_order) filter (where widget_key = 'promos') as promos_sort,
               min(sort_order) filter (where widget_key = 'services') as services_sort
        from home_widgets where app = 'customer' group by franchise_id) l
  where not exists (select 1 from home_widgets w where w.app = 'customer' and w.widget_key = 'offer_cards' and w.franchise_id is not distinct from l.franchise_id);

-- Offers that are on sale right now, in the person's Country: approved, published, online Vendors; active, available, in-stock offers; discount live (today in the territory's time zone).
create view app.live_discounts as
select o.id as offer_id, o.vendor_id, v.shop_name, o.title, o.price_minor, o.discount_price_minor, o.discount_ends_on, o.photo_path, v.lat, v.lng,
       round((o.price_minor - o.discount_price_minor) * 100.0 / nullif(o.price_minor, 0))::integer as discount_percent,
       (select (app.country_for(o.franchise_id)).id) as country_id
from offers o join vendors v on v.id = o.vendor_id
where v.approved and v.published and v.online and o.active and coalesce(o.available, true) and (o.stock is null or o.stock > 0) and app.discount_live(o);

revoke all on app.live_discounts from public, anon, authenticated; -- only the two functions below read it

-- p_lat/p_lng are used only to sort by distance and are never stored. A visitor who is not signed in gets the first Country.
create function public.offer_cards(p_lat double precision default null, p_lng double precision default null, p_limit integer default null) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare c countries; cap integer;
begin
  c := app.country_for(app.my_franchise());
  if c.id is null or not c.offer_cards_enabled then return '[]'::jsonb; end if;
  cap := least(coalesce(p_limit, c.offer_cards_limit), c.offer_cards_limit);
  return coalesce((select jsonb_agg(to_jsonb(r) order by r.distance_m nulls last, r.discount_percent desc, r.offer_id) from (
    select * from (
      select d.offer_id, d.vendor_id, d.shop_name, d.title, d.price_minor, d.discount_price_minor, d.discount_ends_on, d.photo_path, d.discount_percent,
             case when p_lat is null or p_lng is null or d.lat is null or d.lng is null then null
                  else round((2 * 6371000 * asin(sqrt(least(1, power(sin(radians(d.lat - p_lat) / 2), 2) + cos(radians(p_lat)) * cos(radians(d.lat)) * power(sin(radians(d.lng - p_lng) / 2), 2)))))::numeric) end as distance_m
      from app.live_discounts d where d.country_id = c.id) q
    order by q.distance_m nulls last, q.discount_percent desc, q.offer_id limit cap) r), '[]'::jsonb);
end $$;
revoke all on function public.offer_cards(double precision, double precision, integer) from public;
grant execute on function public.offer_cards(double precision, double precision, integer) to anon, authenticated;

-- One number per Vendor for the Offer tag on its card: the biggest live percent among its offers, in the person's Country.
create function public.vendor_offer_percents() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('vendor_id', x.vendor_id, 'percent', x.p) order by x.vendor_id), '[]'::jsonb)
  from (select d.vendor_id, max(d.discount_percent) as p from app.live_discounts d
        where d.country_id = (app.country_for(app.my_franchise())).id group by d.vendor_id) x
$$;
revoke all on function public.vendor_offer_percents() from public;
grant execute on function public.vendor_offer_percents() to anon, authenticated;
