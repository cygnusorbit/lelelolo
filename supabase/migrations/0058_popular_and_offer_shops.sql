-- Most popular (shop page) and the Offer tag (vendor cards).
-- popular_offers: a shop's best-selling services, from real orders that were not cancelled or still waiting. Only the offer ids and counts leave the database, never who ordered.
create function public.popular_offers(p_vendor uuid) returns table (offer_id uuid, sold bigint)
language sql stable security definer set search_path = public as $$
  select oi.offer_id, sum(oi.quantity)::bigint as sold
  from order_items oi join orders o on o.id = oi.order_id
  where o.vendor_id = p_vendor and oi.offer_id is not null and o.status not in ('requested', 'cancelled')
  group by oi.offer_id having sum(oi.quantity) >= 2
  order by sold desc, oi.offer_id limit 3
$$;
-- shops_with_offers: the vendors that have a coupon customers can use right now (the coupon code itself stays private).
create function public.shops_with_offers() returns table (vendor_id uuid)
language sql stable security definer set search_path = public as $$
  select distinct c.vendor_id from vendor_coupons c
  where c.active and (c.expires_at is null or c.expires_at > now()) and (c.max_uses is null or c.used_count < c.max_uses)
$$;
grant execute on function public.popular_offers(uuid) to authenticated;
grant execute on function public.shops_with_offers() to authenticated;
