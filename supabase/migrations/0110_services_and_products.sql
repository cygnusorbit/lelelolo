-- Services and Products are separate (MASTER_PLAN: Offer has type service | product; "a catalog of services and products").
-- Before this, save_vendor_shop never stored a type, so every item was a service and the Products filter found nothing.
-- 1. The type is saved; a product has no duration and never uses the vendor's booking time; its Stock is saved with it.
-- 2. Each item is saved on its own (save_offer, remove_offer), so a phone with an old copy of the shop can no longer
--    undo an item that was added or changed somewhere else.
-- 3. removed_at tells "removed" from "hidden": both were active = false, so removed items came back as hidden on a new phone.
-- Existing items stay services; the vendor moves them with Move to Products.

alter table offers add column removed_at timestamptz;
alter table offers add constraint offers_removed_not_active check (removed_at is null or not active);

-- Checks and writes one service or product of vendor v. Not callable by the apps: save_offer and save_vendor_shop decide who v is.
create function app.write_offer(v vendors, o jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare
  oid uuid := nullif(o->>'id', '')::uuid;
  old offers%rowtype;
  kind text;
  pays app.payment_method[];
  dur integer; disc integer; disc_end date; st integer;
begin
  if v.category_id is null then raise exception 'choose a category first'; end if;
  if btrim(coalesce(o->>'title', '')) = '' or length(o->>'title') > 120 then raise exception 'every service needs a title (up to 120 characters)'; end if;
  if coalesce(o->>'priceMinor', '') !~ '^[0-9]{1,9}$' then raise exception 'invalid price'; end if;
  select coalesce(array_agg(x::app.payment_method), '{}') into pays from jsonb_array_elements_text(coalesce(o->'paymentMethods', '[]'::jsonb)) x;
  if cardinality(pays) = 0 then raise exception 'choose at least one payment method'; end if;
  if coalesce(o->>'discountPriceMinor', '') <> '' and (o->>'discountPriceMinor') !~ '^[0-9]{1,9}$' then raise exception 'invalid discount price'; end if;
  disc := nullif(o->>'discountPriceMinor', '')::integer;
  if disc is not null and disc >= (o->>'priceMinor')::integer then raise exception 'the discount price must be below the normal price'; end if;
  if coalesce(o->>'discountEndsOn', '') <> '' then
    if disc is null then raise exception 'a discount end date needs a discount price'; end if;
    if (o->>'discountEndsOn') !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then raise exception 'invalid discount end date'; end if;
    disc_end := (o->>'discountEndsOn')::date;
  end if;
  if coalesce(o->>'stock', '') <> '' and (o->>'stock') !~ '^[0-9]{1,9}$' then raise exception 'stock cannot be negative'; end if;
  st := nullif(o->>'stock', '')::integer;

  if oid is not null then
    select * into old from offers where id = oid and vendor_id = v.id and removed_at is null for update;
    if not found then raise exception 'unknown offer'; end if;
  end if;
  kind := coalesce(nullif(o->>'type', ''), old.type::text, 'service');
  if kind not in ('service', 'product') then raise exception 'unknown item type'; end if;
  dur := case when kind = 'product' then null else nullif(o->>'durationMinutes', '')::integer end;

  if oid is not null then
    update offers set type = kind::app.offer_type, title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
      discount_price_minor = disc, discount_ends_on = disc_end,
      price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
      service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
      active = coalesce((o->>'active')::boolean, true), category_id = v.category_id,
      -- Orders lower the stock, so it changes here only when the vendor typed a new number (the key is sent).
      stock = case when o ? 'stock' then st else stock end
    where id = oid;
  else
    if (select count(*) from offers where vendor_id = v.id and removed_at is null) >= 200 then raise exception 'too many offers'; end if;
    insert into offers (franchise_id, vendor_id, category_id, type, title, price_minor, discount_price_minor, discount_ends_on, price_is_from,
                        duration_minutes, service_location, payment_methods, active, stock)
    values (v.franchise_id, v.id, v.category_id, kind::app.offer_type, btrim(o->>'title'), (o->>'priceMinor')::integer, disc, disc_end,
            coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
            coalesce((o->>'active')::boolean, true), st)
    returning id into oid;
  end if;
  return oid;
end $$;
revoke all on function app.write_offer(vendors, jsonb) from public, anon, authenticated;

-- One service or product of the signed-in vendor. Resolves to its id.
create function public.save_offer(p_offer jsonb) returns uuid language plpgsql security definer set search_path = public as $$
declare v vendors%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = auth.uid();
  if not found then raise exception 'only vendors can save a shop'; end if;
  return app.write_offer(v, p_offer);
end $$;

-- Taken off the shop for good. The row stays because old orders point to it.
create function public.remove_offer(p_offer uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  update offers set active = false, removed_at = now() where id = p_offer and vendor_id = auth.uid() and removed_at is null;
  if not found then raise exception 'unknown offer'; end if;
end $$;

-- Shop front: the section and the "Available today" switch, without touching the stock.
create function public.set_offer_section(p_offer uuid, p_section uuid, p_available boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if p_section is not null and not exists (select 1 from shop_sections where id = p_section and vendor_id = auth.uid()) then raise exception 'section not found'; end if;
  update offers set section_id = p_section, available = coalesce(p_available, true) where id = p_offer and vendor_id = auth.uid() and removed_at is null;
  if not found then raise exception 'offer not found'; end if;
end $$;

revoke all on function public.save_offer(jsonb), public.remove_offer(uuid), public.set_offer_section(uuid, uuid, boolean) from public, anon;
grant execute on function public.save_offer(jsonb), public.remove_offer(uuid), public.set_offer_section(uuid, uuid, boolean) to authenticated;

-- Same as 0073, but items go through app.write_offer, and are left alone when the app does not send them.
create or replace function public.save_vendor_shop(p_shop jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype;
  cat uuid := nullif(p_shop->>'categoryId', '')::uuid;
  sched jsonb := coalesce(p_shop->'schedule', '[]'::jsonb);
  offs jsonb := coalesce(p_shop->'offers', '[]'::jsonb);
  slot jsonb; o jsonb;
  kept uuid[] := '{}';
  v vendors%rowtype;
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

  select * into v from vendors where id = caller;
  if p_shop ? 'offers' then
    for o in select * from jsonb_array_elements(offs) loop
      kept := kept || app.write_offer(v, o);
    end loop;
    update offers set active = false, removed_at = now() where vendor_id = caller and removed_at is null and not (id = any(kept));
  elsif cat is not null then
    -- The app now saves each item on its own (save_offer), so this call leaves the items alone; they only follow the shop's category.
    update offers set category_id = cat where vendor_id = caller and removed_at is null and category_id <> cat;
  end if;
  return jsonb_build_object('offerIds', to_jsonb(kept));
end $$;

-- Same as 0073, except that products use no booking time.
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
    -- Only services use the vendor's time; a product has no duration.
    if off.type <> 'product' then minutes := minutes + coalesce(off.duration_minutes, 60) * qty; end if;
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
    if minutes = 0 then raise exception 'an order with only products has no time slot'; end if;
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

-- Same as 0073, plus the type of each item.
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
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'type', o.type, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'discount_price_minor', case when app.discount_live(o) then o.discount_price_minor end,
                'discount_ends_on', case when app.discount_live(o) then o.discount_ends_on end,
                'discount_percent', case when app.discount_live(o) and o.price_minor > 0 then round((o.price_minor - o.discount_price_minor) * 100.0 / o.price_minor)::integer end,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
