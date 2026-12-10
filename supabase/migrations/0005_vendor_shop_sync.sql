-- 0005: vendor shop sync (Phase 3b). A vendor's shop, hours, offers and profile photo live in Supabase.
-- Follows docs/MASTER_PLAN.md section 6 (Offer, Category) and section 7 (Vendors).
-- Tested by packages/db-tests (in-process Postgres). The storage part is skipped when the storage schema does not exist.

-- ===== Columns =====
create type app.approval_status as enum ('draft','pending','approved','rejected');

alter table vendors alter column shop_name set default '';
alter table vendors
  add column approval_status app.approval_status not null default 'draft',
  add column profile_photo_path text;
update vendors set approval_status = 'approved' where approved;

alter table offers
  add column price_is_from boolean not null default false,
  add column payment_methods app.payment_method[] not null default '{cash}',
  add constraint offers_payment_methods_nonempty check (cardinality(payment_methods) >= 1);

-- ===== Starting categories (admin can add more; same ids as packages/types/src/seed.ts) =====
insert into categories (id, group_name, name, instant_request) values
  ('00000000-0000-4000-8000-000000000101', 'Home services', 'Plumbing', true),
  ('00000000-0000-4000-8000-000000000102', 'Home services', 'Cleaning', false),
  ('00000000-0000-4000-8000-000000000103', 'Home services', 'Electrician', true),
  ('00000000-0000-4000-8000-000000000104', 'Health', 'Dentist', false)
on conflict (id) do nothing;

-- ===== Sign-up also creates the (empty) shop row for vendors =====
create or replace function app.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
declare
  chosen text := coalesce(new.raw_user_meta_data->>'role', 'customer');
  fid uuid;
begin
  if chosen not in ('customer', 'vendor') then chosen := 'customer'; end if;
  select id into fid from franchises where not is_master order by created_at limit 1;
  insert into profiles (id, role, franchise_id, phone)
  values (new.id, chosen::app.user_role, fid, new.phone)
  on conflict (id) do nothing;
  if chosen = 'vendor' and fid is not null then
    insert into vendors (id, franchise_id) values (new.id, fid) on conflict (id) do nothing;
  end if;
  return new;
end $$;

-- Vendors who signed up before this migration.
insert into vendors (id, franchise_id)
select p.id, p.franchise_id from profiles p
where p.role = 'vendor' and p.franchise_id is not null and not exists (select 1 from vendors v where v.id = p.id);

-- ===== Rules on the shop row =====
-- approved always follows approval_status. Only the franchise staff or Master may approve; a vendor may only
-- send a ready shop for approval (draft/rejected -> pending) or take it back (pending -> draft), and can only go
-- online once approved.
create function app.enforce_vendor_rules() returns trigger language plpgsql as $$
declare
  caller uuid := auth.uid();
  privileged boolean := caller is null or app.is_master() or (tg_op = 'UPDATE' and app.is_staff_of(old.franchise_id));
  missing text;
begin
  if tg_op = 'INSERT' then
    if new.approved and new.approval_status = 'draft' then new.approval_status := 'approved'; end if;
  elsif new.approved is distinct from old.approved and new.approval_status = old.approval_status then
    new.approval_status := case when new.approved then 'approved' else 'pending' end;
  end if;
  new.approved := (new.approval_status = 'approved');

  if tg_op = 'UPDATE' and not privileged then
    if new.franchise_id <> old.franchise_id then raise exception 'cannot change franchise'; end if;
    if new.approval_status is distinct from old.approval_status then
      if not (old.approval_status in ('draft','rejected','pending') and new.approval_status in ('draft','pending')) then
        raise exception 'only the franchise can approve a shop';
      end if;
    end if;
  end if;

  if new.approval_status = 'pending' and (tg_op = 'INSERT' or old.approval_status <> 'pending') then
    missing := case
      when btrim(new.shop_name) = '' then 'shop name'
      when new.category_id is null then 'category'
      when new.profile_photo_path is null then 'profile photo'
      when new.lat is null or new.lng is null then 'shop location'
      when jsonb_typeof(new.schedule) <> 'array' or jsonb_array_length(new.schedule) = 0 then 'weekly hours'
      when not exists (select 1 from offers o where o.vendor_id = new.id and o.active) then 'a service or product'
      else null end;
    if missing is not null then raise exception 'shop is not ready: add your %', missing; end if;
  end if;

  if tg_op = 'UPDATE' and not privileged and new.online and not old.online and not new.approved then
    raise exception 'shop must be approved before going online';
  end if;
  return new;
end $$;

create trigger vendors_rules before insert or update on vendors for each row execute function app.enforce_vendor_rules();

-- ===== Save the whole shop in one step =====
-- p_shop: { shopName, categoryId, lat, lng, schedule: [{weekday,start,end}],
--           offers: [{ id?, title, priceMinor, priceIsFrom, durationMinutes?, serviceLocation, paymentMethods[], active }] }
-- Offers that are no longer listed are hidden, never deleted, because old orders point to them.
-- Returns { offerIds: [...] } in the order sent.
create function public.save_vendor_shop(p_shop jsonb) returns jsonb language plpgsql security definer set search_path = public as $$
declare
  caller uuid := auth.uid();
  me profiles%rowtype;
  cat uuid := nullif(p_shop->>'categoryId', '')::uuid;
  sched jsonb := coalesce(p_shop->'schedule', '[]'::jsonb);
  offs jsonb := coalesce(p_shop->'offers', '[]'::jsonb);
  slot jsonb; o jsonb;
  oid uuid; kept uuid[] := '{}';
  pays app.payment_method[];
  dur integer;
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
    dur := nullif(o->>'durationMinutes', '')::integer;
    oid := nullif(o->>'id', '')::uuid;
    if oid is not null then
      update offers set title = btrim(o->>'title'), price_minor = (o->>'priceMinor')::integer,
        price_is_from = coalesce((o->>'priceIsFrom')::boolean, false), duration_minutes = dur,
        service_location = (o->>'serviceLocation')::app.service_location, payment_methods = pays,
        active = coalesce((o->>'active')::boolean, true), category_id = cat
      where id = oid and vendor_id = caller;
      if not found then raise exception 'unknown offer'; end if;
    else
      insert into offers (franchise_id, vendor_id, category_id, title, price_minor, price_is_from, duration_minutes, service_location, payment_methods, active)
      values (me.franchise_id, caller, cat, btrim(o->>'title'), (o->>'priceMinor')::integer,
              coalesce((o->>'priceIsFrom')::boolean, false), dur, (o->>'serviceLocation')::app.service_location, pays,
              coalesce((o->>'active')::boolean, true))
      returning id into oid;
    end if;
    kept := kept || oid;
  end loop;

  update offers set active = false where vendor_id = caller and active and not (id = any(kept));
  return jsonb_build_object('offerIds', to_jsonb(kept));
end $$;

revoke all on function public.save_vendor_shop(jsonb) from public, anon;
grant execute on function public.save_vendor_shop(jsonb) to authenticated;

-- The photo path may only point inside the vendor's own folder of the vendor-photos bucket.
create function public.set_vendor_photo(p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only vendors can set a shop photo'; end if;
  if p_path is null or p_path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  update vendors set profile_photo_path = p_path where id = auth.uid();
end $$;
revoke all on function public.set_vendor_photo(text) from public, anon;
grant execute on function public.set_vendor_photo(text) to authenticated;

-- A vendor may no longer set the photo path directly (it must pass set_vendor_photo).
revoke update on vendors from authenticated;
grant update (shop_name, category_id, lat, lng, schedule, published, online, approved, approval_status) on vendors to authenticated;

-- ===== Storage: public profile photos, each vendor writes only inside their own folder =====
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('vendor-photos', 'vendor-photos', true) on conflict (id) do nothing;
    execute $p$create policy vendor_photos_read on storage.objects for select to anon, authenticated using (bucket_id = 'vendor-photos')$p$;
    execute $p$create policy vendor_photos_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy vendor_photos_update on storage.objects for update to authenticated
      using (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy vendor_photos_delete on storage.objects for delete to authenticated
      using (bucket_id = 'vendor-photos' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
  end if;
end $$;
