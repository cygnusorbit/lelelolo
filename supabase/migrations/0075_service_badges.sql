-- Service badge (Customer Home, Grab parity): a small badge "up to N%" on a service tile when a Vendor in that service, in the person's Country, has a live Discount price.
-- Plan lines: MASTER_PLAN "Not built yet: badges on service pictures" and the Names table row "Service badge" (approved 2026-12-17). Reads the same live discounts as Offer cards (migration 0074).

-- The view gets the offer's category at the end (a view may only gain columns at the end).
create or replace view app.live_discounts as
select o.id as offer_id, o.vendor_id, v.shop_name, o.title, o.price_minor, o.discount_price_minor, o.discount_ends_on, o.photo_path, v.lat, v.lng,
       round((o.price_minor - o.discount_price_minor) * 100.0 / nullif(o.price_minor, 0))::integer as discount_percent,
       (select (app.country_for(o.franchise_id)).id) as country_id,
       o.category_id
from offers o join vendors v on v.id = o.vendor_id
where v.approved and v.published and v.online and o.active and coalesce(o.available, true) and (o.stock is null or o.stock > 0) and app.discount_live(o);

-- One number per service (category) for its badge: the biggest live percent among its offers, in the person's Country.
create function public.category_offer_percents() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('category_id', x.category_id, 'percent', x.p) order by x.category_id), '[]'::jsonb)
  from (select d.category_id, max(d.discount_percent) as p from app.live_discounts d
        where d.country_id = (app.country_for(app.my_franchise())).id and d.category_id is not null group by d.category_id) x
$$;
revoke all on function public.category_offer_percents() from public;
grant execute on function public.category_offer_percents() to anon, authenticated;
