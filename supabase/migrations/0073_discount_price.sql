-- Release 1 (Foundation): a Vendor can give an offer a Discount price, optionally until a day.
-- Orders charge the discount while it is live and keep the Normal price on each order line.
-- Names (MASTER_PLAN section 14): Normal price, Discount price, Discount ends on.

alter table offers
  add column discount_price_minor integer check (discount_price_minor is null or discount_price_minor >= 0),
  add column discount_ends_on date,
  add constraint offers_discount_below_price check (discount_price_minor is null or discount_price_minor < price_minor),
  add constraint offers_discount_end_needs_discount check (discount_ends_on is null or discount_price_minor is not null);

-- The price the Customer was charged is price_minor; the Normal price at that time is kept beside it.
alter table order_items add column normal_price_minor integer check (normal_price_minor is null or normal_price_minor >= 0);

-- A discount is live until the end of its last day, counted in the territory's time zone (franchises.timezone).
create function app.discount_live(o offers) returns boolean language sql stable security definer set search_path = public as $$
  select o.discount_price_minor is not null
     and (o.discount_ends_on is null or o.discount_ends_on >= (now() at time zone (select f.timezone from franchises f where f.id = o.franchise_id))::date)
$$;
create function app.effective_price(o offers) returns integer language sql stable security definer set search_path = public as $$
  select case when app.discount_live(o) then o.discount_price_minor else o.price_minor end
$$;
revoke all on function app.discount_live(offers) from public;
revoke all on function app.effective_price(offers) from public;
grant execute on function app.discount_live(offers) to anon, authenticated;
grant execute on function app.effective_price(offers) to anon, authenticated;

create or replace function public.save_vendor_shop(p_shop jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype;
  cat uuid := nullif(p_shop->>'categoryId', '')::uuid;
  sched jsonb := coalesce(p_shop->'schedule', '[]'::jsonb);
  offs jsonb := coalesce(p_shop->'offers', '[]'::jsonb);
  slot jsonb; o jsonb;
  oid uuid; kept uuid[] := '{}';
  pays app.payment_method[];
  dur integer; disc integer; disc_end date;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if not found or me.role <> 'vendor' then raise exception 'only vendors can save a shop'; end if;
  if me.franchise_id is null then raise exception 'your account is not linked to a franchise yet'; end if;
  if jsonb_typeof(sched) <> 'array' or jsonb_typeof(offs) <> 'array' then raise exception 'invalid shop data'; end if;
  if jsonb_array_length(offs) > 200 then raise exception 'too many offers'; end if;
  if cat is not null and not exists (select 1 from categories where id = cat and active) then raise exception 'unknown category'; end if;
  if jsonb_array_length(offs) > 0 and cat is null then raise exception 'choose a category first'; end if;

  for slot in select * from jsonb_array_elements(sched) loop
    if (slot->>'weekday') !~ '^[0-6]$'
       or (slot->>'start') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'end') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'
       or (slot->>'start') >= (slot->>'end') then
      raise exception 'invalid weekly hours';
    end if;
  end loop;

  insert into vendors (id, franchise_id, shop_name, category_id, lat, lng, schedule, published)
  values (caller, me.franchise_id, btrim(coalesce(p_shop->>'shopName', '')), cat,
          nullif(p_shop->>'lat', '')::double precision, nullif(p_shop->>'lng', '')::double precision, sched, true)
  on conflict (id) do update set
    shop_name = excluded.shop_name, category_id = excluded.category_id,
    lat = excluded.lat, lng = excluded.lng, schedule = excluded.schedule, published = true;

  for o in select * from jsonb_array_elements(offs) loop
    if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
    if (o->>'priceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
    select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
    if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
    if coalesce(o->>'discountPriceMinor', '') <> '' and (o->>'discountPriceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid discount price'; end if;
    disc := nullif(o->>'discountPriceMinor', '')::integer;
    if disc is not null and disc >= (o->>'priceMinor')::integer then raise exception 'the discount price must be below the normal price'; end if;
    disc_end := null;
    if coalesce(o->>'discountEndsOn', '') <> '' then
      if disc is null then raise exception 'a discount end date needs a discount price'; end if;
      if (o->>'discountEndsOn') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then raise exception 'invalid discount end date'; end if;
      disc_end := (o->>'discountEndsOn')::date;
    end if;
    dur := nullif(o->>'durationMinutes', '')::integer;
    oid := nullif(o->>'id', '')::uuid;
    if oid is not null then
      update offers set title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer, discount_price_minor = disc, discount_ends_on = disc_end,
        price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
        service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
        active = coalesce((o->>'active')::boolean, true), category_id = cat
      where id = oid and vendor_id = caller;
      if not found then raise exception 'unknown offer'; end if;
    else
      insert into offers (franchise_id, vendor_id, category_id, title, price_minor, discount_price_minor, discount_ends_on, price_is_from, duration_minutes, service_location, payment_methods, active)
      values (me.franchise_id, caller, cat, btrim(o->>'title'), (o->>'priceMinor')::integer, disc, disc_end,
              coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
              coalesce((o->>'active')::boolean, true))
      returning id into oid;
    end if;
    kept := kept || oid;
  end loop;

  update offers set active = false where vendor_id = caller and active and not (id = any(kept));
  return jsonb_build_object('offerIds', to_jsonb(kept));
end $$;

create or replace function public.place_order(
  p_vendor uuid, p_items jsonb, p_start timestamptz, p_payment app.payment_method,
  p_lat double precision default null, p_lng double precision default null,
  p_fulfilment app.fulfilment default 'at_my_place', p_coupon text default null
) returns uuid language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype; v vendors%rowtype; fr franchises%rowtype; off offers%rowtype; cp vendor_coupons%rowtype;
  item jsonb; qty integer; total integer := 0; minutes integer := 0; discount integer := 0;
  ends timestamptz; new_id uuid; conv uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role <> 'customer' then raise exception 'only customers can place orders'; end if;
  select * into v from vendors where id = p_vendor;
  if v.id is null or not v.approved or not v.published then raise exception 'this provider is not available'; end if;
  if v.franchise_id is distinct from me.franchise_id then raise exception 'this provider is not in your area'; end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) = 0 or jsonb_array_length(p_items) > 20 then
    raise exception 'choose at least one service';
  end if;
  if (p_lat is null) <> (p_lng is null) or p_lat not between -90 and 90 or p_lng not between -180 and 180 then
    raise exception 'invalid location';
  end if;
  if p_fulfilment = 'pickup' and coalesce(btrim(v.address), '') = '' then raise exception 'pickup is not available at this shop'; end if;

  for item in select * from jsonb_array_elements(p_items) loop
    qty := (item->>'quantity')::integer;
    if qty is null or qty < 1 or qty > 99 then raise exception 'invalid quantity'; end if;
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active for update;
    if off.id is null then raise exception 'service not found'; end if;
    if not off.available then raise exception 'this item is not available today'; end if;
    if off.stock is not null then
      if off.stock < qty then raise exception 'not enough stock'; end if;
      update offers set stock = stock - qty where id = off.id;
    end if;
    total := total + app.effective_price(off) * qty;
    minutes := minutes + coalesce(off.duration_minutes, 60) * qty;
  end loop;

  if p_coupon is not null and btrim(p_coupon) <> '' then
    select * into cp from vendor_coupons where vendor_id = p_vendor and code = upper(btrim(p_coupon)) for update;
    if cp.id is null or not cp.active or (cp.expires_at is not null and cp.expires_at < now())
       or (cp.max_uses is not null and cp.used_count >= cp.max_uses) or total < cp.min_total_minor then
      raise exception 'this coupon cannot be used';
    end if;
    discount := least(total, case when cp.percent_off is not null then (total * cp.percent_off) / 100 else cp.amount_off_minor end);
    update vendor_coupons set used_count = used_count + 1 where id = cp.id;
  end if;

  if p_start is not null then
    if p_start <= now() then raise exception 'choose a time in the future'; end if;
    ends := p_start + make_interval(mins => minutes);
    if not app.slot_in_schedule(p_vendor, p_start, ends) then
      if (p_start at time zone (select timezone from franchises where id = v.franchise_id))::date <> (ends at time zone (select timezone from franchises where id = v.franchise_id))::date then
        raise exception 'a booking must finish on the same day';
      end if;
      raise exception 'the provider is not working at that time';
    end if;
  end if;

  insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method, booked_start, booked_end, rounded_lat, rounded_lng, fulfilment, coupon_code, discount_minor)
  values (v.franchise_id, caller, p_vendor, total - discount, p_payment, p_start, ends,
          case when p_lat is null then null else round(p_lat::numeric, 2)::double precision end,
          case when p_lng is null then null else round(p_lng::numeric, 2)::double precision end,
          p_fulfilment, case when discount > 0 or cp.id is not null then cp.code end, discount)
  returning id into new_id;

  for item in select * from jsonb_array_elements(p_items) loop
    select * into off from offers where id = (item->>'offer_id')::uuid and vendor_id = p_vendor and active;
    insert into order_items (order_id, franchise_id, offer_id, title, price_minor, normal_price_minor, quantity)
    values (new_id, v.franchise_id, off.id, off.title, app.effective_price(off), off.price_minor, (item->>'quantity')::integer);
  end loop;

  if p_lat is not null then
    insert into order_private_location (order_id, lat, lng) values (new_id, p_lat, p_lng);
  end if;

  select c.id into conv from conversations c
  where c.order_id is null
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = caller)
    and exists (select 1 from conversation_members m where m.conversation_id = c.id and m.user_id = p_vendor)
  order by c.id limit 1;
  if conv is null then
    insert into conversations (franchise_id, order_id) values (v.franchise_id, new_id) returning id into conv;
    insert into conversation_members (conversation_id, user_id) values (conv, caller), (conv, p_vendor);
  else
    update conversations set order_id = new_id where id = conv;
  end if;
  return new_id;
end $$;

create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'founding', v.founding_at is not null, 'theme_color', public.shop_theme(v.id),
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,
                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,
                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
