-- Dummy data for the TEST project only (never run on production).
-- Three Countries (Thailand already exists), a territory in Vietnam and Japan, 4 Vendors and 2 Customers each.
-- Every row made here has an id starting with dddddddd- (Countries, franchises, users, offers) and
-- the e-mails end with @dummy.lelelolo.test. dummy_data_remove.sql deletes exactly those rows.
-- The dummy users have no password, so nobody can sign in as them. Safe to run twice.
-- Money is stored in the smallest unit of each currency: THB in satang (x100), VND and JPY have no decimals.
do $$
declare
  th uuid; vn constant uuid := 'dddddddd-0000-4000-8000-000000000001'; jp constant uuid := 'dddddddd-0000-4000-8000-000000000002';
  f_th uuid; f_vn constant uuid := 'dddddddd-0000-4000-8000-000000000101'; f_jp constant uuid := 'dddddddd-0000-4000-8000-000000000102';
  cats uuid[] := array['00000000-0000-4000-8000-000000000101','00000000-0000-4000-8000-000000000102','00000000-0000-4000-8000-000000000103','00000000-0000-4000-8000-000000000104']::uuid[];
  c record; v record; k int; n int := 0; uid uuid; oid_ uuid; base int; disc int;
begin
  select id into th from countries where code = 'TH';
  select id into f_th from franchises where not is_master and country_id = th order by created_at limit 1;
  if f_th is null then raise exception 'no Thai territory found: nothing to attach the Thai dummy data to'; end if;

  insert into countries (id, code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values
    (vn, 'VN', 'Vietnam', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km'),
    (jp, 'JP', 'Japan', 'JPY', 'en', 'Asia/Tokyo', '+81', 'ymd', 'km')
  on conflict (id) do nothing;
  insert into translations (entity, entity_id, field, language_code, text_value, source) values
    ('country', vn, 'title', 'th', 'เวียดนาม', 'typed'),
    ('country', jp, 'title', 'th', 'ญี่ปุ่น', 'typed')
  on conflict (entity, entity_id, field, language_code) do nothing;
  insert into franchises (id, name, plan, is_master, timezone, country_id) values
    (f_vn, 'Hanoi (dummy)', 'standard', false, 'Asia/Ho_Chi_Minh', vn),
    (f_jp, 'Tokyo (dummy)', 'standard', false, 'Asia/Tokyo', jp)
  on conflict (id) do nothing;

  -- c: territory; unit = how many minor units one whole price step is worth (THB satang 100, VND/JPY 1)
  for c in select * from (values
    ('TH', f_th, 13.7563, 100.5018, 100, 'th', '+66'),
    ('VN', f_vn, 21.0285, 105.8542, 1, 'vi', '+84'),
    ('JP', f_jp, 35.6762, 139.6503, 1, 'ja', '+81')) as t(code, fid, lat, lng, unit, lang, pc)
  loop
    -- 2 Customers
    for k in 1..2 loop
      n := n + 1;
      uid := format('dddddddd-0000-4000-8000-%s', lpad((200 + n)::text, 12, '0'))::uuid;
      insert into auth.users (id, aud, role, email, email_confirmed_at, raw_user_meta_data, created_at, updated_at)
      values (uid, 'authenticated', 'authenticated', lower(c.code) || '.customer' || k || '@dummy.lelelolo.test', now(), jsonb_build_object('role', 'customer'), now(), now())
      on conflict (id) do nothing;
      update profiles set franchise_id = c.fid, display_name = c.code || ' Customer ' || k, email = lower(c.code) || '.customer' || k || '@dummy.lelelolo.test' where id = uid;
    end loop;
    -- 4 Vendors, each with 2 offers
    for k in 1..4 loop
      n := n + 1;
      uid := format('dddddddd-0000-4000-8000-%s', lpad((300 + n)::text, 12, '0'))::uuid;
      insert into auth.users (id, aud, role, email, email_confirmed_at, raw_user_meta_data, created_at, updated_at)
      values (uid, 'authenticated', 'authenticated', lower(c.code) || '.vendor' || k || '@dummy.lelelolo.test', now(), jsonb_build_object('role', 'vendor'), now(), now())
      on conflict (id) do nothing;
      update profiles set franchise_id = c.fid, display_name = c.code || ' Vendor ' || k, email = lower(c.code) || '.vendor' || k || '@dummy.lelelolo.test' where id = uid;
      update vendors set franchise_id = c.fid, shop_name = c.code || ' ' || (array['Plumber','Cleaner','Electrician','Dentist'])[k] || ' (dummy)',
        category_id = cats[k], approved = true, approval_status = 'approved', published = true, online = true,
        lat = c.lat + (k - 2.5) * 0.004, lng = c.lng + (k - 2.5) * 0.004, comes_to_you = true,
        description = 'Dummy shop for testing. Prices are in the local currency of its Country.',
        schedule = '[{"day":1,"open":"09:00","close":"18:00"}]'::jsonb
      where id = uid;
      for j in 1..2 loop
        oid_ := format('dddddddd-0000-4000-8000-%s', lpad((400 + n * 10 + j)::text, 12, '0'))::uuid;
        -- THB 350 / 600, VND 150000 / 300000, JPY 3000 / 6000, scaled a little per Vendor
        base := (case c.code when 'TH' then 350 when 'VN' then 150000 else 3000 end) * j * (1 + (k - 1) * 0.1)::numeric * c.unit;
        base := round(base / (case c.code when 'TH' then 5 * c.unit else 1000 end)) * (case c.code when 'TH' then 5 * c.unit else 1000 end);
        -- Vendor 1 and 2: live discount (one with an end day), Vendor 3: expired discount, Vendor 4: none
        disc := case when k <= 2 and j = 1 then (base * 0.8)::int when k = 3 and j = 1 then (base * 0.7)::int else null end;
        insert into offers (id, franchise_id, vendor_id, category_id, type, title, price_minor, service_location, active, duration_minutes, discount_price_minor, discount_ends_on)
        values (oid_, c.fid, uid, cats[k], 'service', (array['Basic','Full'])[j] || ' service ' || c.code || k, base, 'at_customer', true, 60 * j, disc,
          case when k = 2 and j = 1 then (now() at time zone (select timezone from franchises where id = c.fid))::date + 7
               when k = 3 and j = 1 then (now() at time zone (select timezone from franchises where id = c.fid))::date - 3 end)
        on conflict (id) do nothing;
      end loop;
    end loop;
  end loop;
end $$;
