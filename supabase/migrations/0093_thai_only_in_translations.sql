-- 0093: Thai lives ONLY in translations (step 5d-3, part 1: nothing is dropped yet).
-- The old _th columns stay (unused, no longer written) until migration 0094 drops them, so this step can still be undone.
-- notifications.title_th/body_th and push_outbox.title_th/body_th are NOT touched: they are the copies saved at send time.

drop trigger if exists badges_thai_sync on badges;
drop trigger if exists categories_thai_sync on categories;
drop trigger if exists countries_thai_sync on countries;
drop trigger if exists franchises_thai_sync on franchises;
drop trigger if exists home_promos_thai_sync on home_promos;
drop trigger if exists member_tiers_thai_sync on member_tiers;
drop trigger if exists notices_thai_sync on notices;
drop function if exists app.badge_thai_to_translations();
drop function if exists app.category_thai_to_translations();
drop function if exists app.country_thai_to_translations();
drop function if exists app.franchise_thai_to_translations();
drop function if exists app.promo_thai_to_translations();
drop function if exists app.notice_thai_to_translations();
drop function if exists app.tier_thai_to_translations();
drop function if exists app.sync_thai_translation(text, uuid, text, text);

-- Saving and removing a translation no longer copies Thai into the old columns. Thai is removable like any language.
create or replace function public.save_translation(p_entity text, p_id uuid, p_field text, p_language text, p_text text, p_source text) returns boolean
language plpgsql security definer set search_path = public as $$
declare v_franchise uuid; v_text text := btrim(coalesce(p_text, '')); v_old text;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_entity = 'promo' then
    select franchise_id into v_franchise from home_promos where id = p_id;
    if not found then raise exception 'item not found'; end if;
    if not app.can_edit_promo(v_franchise) then raise exception 'not allowed'; end if;
  elsif p_entity = 'notice' then
    select franchise_id into v_franchise from notices where id = p_id;
    if not found then raise exception 'item not found'; end if;
    if not (app.is_master() or app.is_staff_of(v_franchise)) then raise exception 'not allowed'; end if;
  elsif p_entity = 'category' then
    if not exists (select 1 from categories where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'tier' then
    if not exists (select 1 from member_tiers where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'badge' then
    if not exists (select 1 from badges where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'country' then
    if not exists (select 1 from countries where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'franchise' then
    if not exists (select 1 from franchises where id = p_id and not is_master) then raise exception 'item not found'; end if;
    if not app.can_edit_brand(p_id) then raise exception 'not allowed'; end if;
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') then raise exception 'unknown field'; end if;
  if p_source is null or p_source not in ('typed', 'machine') then raise exception 'source must be typed or machine'; end if;
  if p_language = 'en' then raise exception 'English is the base text: change it in the item itself'; end if;
  if not exists (select 1 from languages where code = p_language and active) then raise exception 'unknown or switched-off language'; end if;
  if v_text = '' then raise exception 'the text is empty'; end if;
  if char_length(v_text) > app.translation_limit(p_entity, p_field) then raise exception 'the text is longer than % letters', app.translation_limit(p_entity, p_field); end if;
  select text_value into v_old from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language and source = 'typed';
  if p_source = 'machine' and v_old is not null then return false; end if;
  insert into translations (entity, entity_id, field, language_code, text_value, source, updated_by) values (p_entity, p_id, p_field, p_language, v_text, p_source, auth.uid())
  on conflict (entity, entity_id, field, language_code) do update set text_value = excluded.text_value, source = excluded.source, updated_at = now(), updated_by = excluded.updated_by;
  return true;
end $$;

create or replace function public.delete_translation(p_entity text, p_id uuid, p_field text, p_language text) returns boolean
language plpgsql security definer set search_path = public as $$
declare v_franchise uuid; n integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_entity = 'promo' then
    select franchise_id into v_franchise from home_promos where id = p_id;
    if not found then raise exception 'item not found'; end if;
    if not app.can_edit_promo(v_franchise) then raise exception 'not allowed'; end if;
  elsif p_entity = 'notice' then
    select franchise_id into v_franchise from notices where id = p_id;
    if not found then raise exception 'item not found'; end if;
    if not (app.is_master() or app.is_staff_of(v_franchise)) then raise exception 'not allowed'; end if;
  elsif p_entity = 'category' then
    if not exists (select 1 from categories where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'tier' then
    if not exists (select 1 from member_tiers where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'badge' then
    if not exists (select 1 from badges where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'country' then
    if not exists (select 1 from countries where id = p_id) then raise exception 'item not found'; end if;
    if not app.is_master() then raise exception 'not allowed'; end if;
  elsif p_entity = 'franchise' then
    if not exists (select 1 from franchises where id = p_id and not is_master) then raise exception 'item not found'; end if;
    if not app.can_edit_brand(p_id) then raise exception 'not allowed'; end if;
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') then raise exception 'unknown field'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  return n > 0;
end $$;

-- Promo: no Thai parameters.
drop function if exists public.save_promo(uuid, uuid, text, text, text, text, text, uuid, timestamptz, timestamptz, integer, boolean);
create function public.save_promo(p_id uuid, p_franchise uuid, p_title_en text, p_body_en text, p_action text, p_category uuid,
  p_starts_at timestamptz, p_ends_at timestamptz, p_sort integer, p_active boolean) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_old uuid;
begin
  if not app.can_edit_promo(p_franchise) then raise exception 'not allowed'; end if;
  if p_id is not null then
    select franchise_id into v_old from home_promos where id = p_id;
    if not found then raise exception 'promo not found'; end if;
    if not app.can_edit_promo(v_old) then raise exception 'not allowed'; end if;
  end if;
  if btrim(coalesce(p_title_en, '')) = '' then raise exception 'write the title in English'; end if;
  if p_action = 'category' and p_category is null then raise exception 'choose the category this promo opens'; end if;
  if p_ends_at is not null and p_ends_at <= coalesce(p_starts_at, now()) then raise exception 'the end must be after the start'; end if;
  if p_id is null then
    insert into home_promos (franchise_id, title_en, body_en, action, category_id, starts_at, ends_at, sort_order, active, updated_by)
    values (p_franchise, btrim(p_title_en), btrim(coalesce(p_body_en, '')), p_action,
            case when p_action = 'category' then p_category end, coalesce(p_starts_at, now()), p_ends_at, coalesce(p_sort, 0), coalesce(p_active, true), auth.uid())
    returning id into v_id;
  else
    update home_promos set franchise_id = p_franchise, title_en = btrim(p_title_en), body_en = btrim(coalesce(p_body_en, '')), action = p_action,
      category_id = case when p_action = 'category' then p_category end, starts_at = coalesce(p_starts_at, starts_at), ends_at = p_ends_at,
      sort_order = coalesce(p_sort, 0), active = coalesce(p_active, true), updated_by = auth.uid()
    where id = p_id returning id into v_id;
  end if;
  return v_id;
end $$;
grant execute on function public.save_promo(uuid, uuid, text, text, text, uuid, timestamptz, timestamptz, integer, boolean) to authenticated;

-- Notice: the Thai title and text are only the copies saved into each person's inbox and push at send time (optional).
drop function if exists public.send_notice(uuid, text, text, text, text);
create function public.send_notice(p_franchise uuid, p_title_en text, p_body_en text, p_title_th text default null, p_body_th text default null) returns integer
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); n integer; nid uuid;
begin
  if u is null then raise exception 'sign in first'; end if;
  if p_franchise is null then
    if not app.is_master() then raise exception 'only the master account can send to everyone'; end if;
  elsif not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'you cannot send for this franchise'; end if;
  if btrim(coalesce(p_title_en, '')) = '' then raise exception 'write the title in English'; end if;
  if (select count(*) from notices where franchise_id is not distinct from p_franchise and created_at > now() - interval '1 day') >= 3 then raise exception 'at most 3 notices a day for each audience'; end if;
  insert into notices (franchise_id, title_en, body_en, sent_by) values (p_franchise, btrim(p_title_en), btrim(coalesce(p_body_en, '')), u) returning id into nid;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data)
    select p.id, 'promotions', btrim(p_title_en), btrim(coalesce(p_body_en, '')), nullif(btrim(coalesce(p_title_th, '')), ''), nullif(btrim(coalesce(p_body_th, '')), ''), jsonb_build_object('noticeId', nid)
    from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise);
  get diagnostics n = row_count;
  update notices set recipients = n where id = nid;
  insert into push_outbox (user_id, title, body, title_th, body_th, data)
    select t.user_id, btrim(p_title_en), btrim(coalesce(p_body_en, '')), nullif(btrim(coalesce(p_title_th, '')), ''), nullif(btrim(coalesce(p_body_th, '')), ''), jsonb_build_object('noticeId', nid)
    from (select distinct d.user_id from device_push_tokens d join profiles p on p.id = d.user_id where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)) t
    left join notification_prefs np on np.user_id = t.user_id where coalesce(np.promotions, true);
  return n;
end $$;
grant execute on function public.send_notice(uuid, text, text, text, text) to authenticated;

-- Category requirements: the disclaimer's other languages are translations.
drop function if exists public.set_category_requirements(uuid, text[], text, text, text);
create function public.set_category_requirements(p_category uuid, p_documents text[], p_disclaimer_en text, p_privacy text) returns void
language plpgsql security definer set search_path = public as $$
declare docs text[]; d text; en text := nullif(btrim(coalesce(p_disclaimer_en, '')), ''); v uuid;
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if not exists (select 1 from categories where id = p_category) then raise exception 'category not found'; end if;
  docs := '{}';
  foreach d in array coalesce(p_documents, '{}') loop
    d := btrim(d);
    if d = '' then continue; end if;
    if char_length(d) not between 2 and 60 then raise exception 'document names must be 2 to 60 characters'; end if;
    if not (d = any(docs)) then docs := docs || d; end if;
  end loop;
  if array_length(docs, 1) > 8 then raise exception 'a category can require 8 documents at most'; end if;
  if char_length(coalesce(en, '')) > 500 then raise exception 'disclaimer is too long'; end if;
  if p_privacy not in ('standard', 'private') then raise exception 'privacy level is not allowed'; end if;
  update categories set required_documents = docs, disclaimer_en = en, privacy_level = p_privacy where id = p_category;
  for v in select id from vendors where category_id = p_category loop perform app.refresh_verified(v); end loop;
end $$;
grant execute on function public.set_category_requirements(uuid, text[], text, text) to authenticated;

-- Franchise brand: the invite message's other languages are translations.
drop function if exists public.set_franchise_brand(uuid, text, text, text, text);
create function public.set_franchise_brand(p_franchise uuid, p_display_name text, p_line_handle text, p_invite_en text) returns void
language plpgsql security definer set search_path = public as $$
declare v_name text := nullif(btrim(coalesce(p_display_name, '')), ''); v_line text := nullif(regexp_replace(btrim(coalesce(p_line_handle, '')), '^@', ''), '');
  v_en text := nullif(btrim(coalesce(p_invite_en, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if not app.can_edit_brand(p_franchise) then raise exception 'not allowed'; end if;
  if v_name is not null and char_length(v_name) > 60 then raise exception 'display name is too long'; end if;
  if v_line is not null and v_line !~ '^[A-Za-z0-9._-]{3,40}$' then raise exception 'LINE account looks wrong'; end if;
  if v_en is not null and char_length(v_en) > 400 then raise exception 'invite message is too long'; end if;
  update franchises set display_name = v_name, line_handle = v_line, invite_template_en = v_en where id = p_franchise;
end $$;
grant execute on function public.set_franchise_brand(uuid, text, text, text) to authenticated;


-- Campaign messages: the invite wording comes from the template, then the franchise translation in the campaign language; no Thai column.
create or replace function app.campaign_body(p_recipient uuid, p_step text) returns text language plpgsql stable security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; f franchises; s campaign_settings; th boolean; nm text; link text; tpl text; body text;
begin
  select * into r from invite_recipients where id = p_recipient;
  select * into c from invite_campaigns where id = r.campaign_id;
  select * into f from franchises where id = c.franchise_id;
  select * into s from campaign_settings;
  th := c.language = 'th';
  nm := coalesce(nullif(r.name, ''), case when th then 'คุณ' else 'there' end);
  link := s.link_base || '/invite/' || r.token;
  if p_step = 'invite' then
    tpl := coalesce(c.template,
      (select t.text_value from translations t where t.entity = 'franchise' and t.entity_id = f.id and t.field = 'body' and t.language_code = c.language),
      case when th then null else f.invite_template_en end,
      case when th then 'สวัสดี {name} เชิญคุณลงบริการบน lelelolo ให้ลูกค้าใกล้ๆ ค้นหาและจองคุณ สมัครฟรี: {link}' else 'Hi {name}, you are invited to put your services on lelelolo, where customers nearby find and book you. Join free: {link}' end);
    body := replace(replace(tpl, '{name}', nm), '{link}', link);
    if position(link in body) = 0 then body := body || ' ' || link; end if;
  elsif p_step = 'reminder' then
    body := case when th then 'สวัสดี ' || nm || ' เตือนความจำ: ลูกค้าใกล้ๆ กำลังมองหาผู้ให้บริการอย่างคุณบน lelelolo สมัครฟรี: ' || link
      else 'Hi ' || nm || ', a reminder: customers nearby are looking for providers like you on lelelolo. Join free: ' || link end;
  elsif p_step = 'nudge' then
    body := case when th then 'สวัสดี ' || nm || ' ร้านของคุณบน lelelolo เกือบพร้อมแล้ว เปิดแอปเพื่อเพิ่มรูป บริการ และเวลาทำการ ลูกค้าจะได้พบคุณ: ' || link
      else 'Hi ' || nm || ', your lelelolo shop is almost ready. Open the app to add your photo, services and hours so customers can find you: ' || link end;
  elsif p_step = 'live' then
    body := case when th then 'สวัสดี ' || nm || ' ร้านของคุณบน lelelolo เปิดแล้ว ลูกค้าใกล้ๆ ค้นหาและจองคุณได้แล้ว'
      else 'Hi ' || nm || ', your lelelolo shop is live. Customers nearby can now find and book you.' end;
  else
    body := case when th then 'เคล็ดลับ: เปิดสถานะออนไลน์ในเวลาทำงานและตอบคำขอให้เร็ว ผู้ให้บริการส่วนใหญ่ได้งานแรกด้วยวิธีนี้'
      else 'Tip: switch the app to Online during your working hours and answer requests quickly. That is how most providers win their first job.' end;
  end if;
  return body || E'\n' || case when th then 'หยุดรับข้อความ: ' else 'Stop these messages: ' end || link;
end $$;

-- My progress: badge names for other languages come from my_badge_names, so the Thai column is no longer returned.
create or replace function public.my_progress() returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); x integer; lvl integer; v_coins integer; coin uuid;
begin
  if u is null then raise exception 'sign in first'; end if;
  perform app.release_user_rewards(u);
  select coalesce(xp, 0) into x from user_xp where user_id = u;
  x := coalesce(x, 0);
  lvl := app.level_for(x);
  v_coins := coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0);
  select id into coin from token_types where code = 'COIN';
  return jsonb_build_object(
    'coins', v_coins,
    'pending_coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'pending'), 0),
    'xp', x, 'level', lvl, 'xp_for_next_level', (lvl * lvl) * 100,
    'coins_value_minor', case when coin is not null and app.coin_rate_exists(now()) then app.token_value_minor(coin, v_coins, 'THB', now()) end,
    'currency', 'THB',
    'badges', coalesce((
      select jsonb_agg(jsonb_build_object('code', b.code, 'name_en', b.name_en, 'icon', b.icon, 'awarded_at', ub.awarded_at) order by ub.awarded_at desc)
      from user_badges ub join badges b on b.code = ub.badge_code where ub.user_id = u and b.active), '[]'::jsonb));
end $$;
