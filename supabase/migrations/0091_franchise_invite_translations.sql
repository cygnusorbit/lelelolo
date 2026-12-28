-- Translations step 5c-5: the franchise invite message in any language, and invitation campaigns in any switched-on language.
-- English stays in franchises.invite_template_en. Thai is kept in invite_template_th AND in translations until the old column is dropped (step 5d).
-- A franchise has one translated field: 'body' (the invite message, 400 letters). The Master, or the franchise's own staff while it is White-label, writes it (app.can_edit_brand).
-- A campaign may now be in any active language. Its invite uses: the campaign's own message, else the franchise's message in that language, else the franchise's English message, else the platform's English wording.
-- The reminder, nudge, shop-live and tip messages still exist only in English and Thai: in any other language they are sent in English (a later step translates them).
alter table translations drop constraint translations_entity_check;
alter table translations add constraint translations_entity_check check (entity in ('promo', 'notice', 'category', 'tier', 'badge', 'country', 'franchise'));
alter table translations add constraint translations_franchise_fields check (entity <> 'franchise' or field = 'body');

alter table invite_campaigns drop constraint invite_campaigns_language_check;
alter table invite_campaigns add constraint invite_campaigns_language_fkey foreign key (language) references languages(code);

create or replace function app.translation_limit(p_entity text, p_field text) returns integer language sql immutable as
$$ select case when p_entity = 'category' and p_field = 'body' then 500 when p_entity = 'tier' and p_field = 'title' then 30 when p_entity = 'tier' then 600
  when p_entity = 'badge' then 40 when p_entity = 'franchise' then 400
  when p_field = 'title' then 60 when p_entity = 'promo' then 160 else 300 end $$;

create or replace function app.can_read_translation(p_entity text, p_id uuid) returns boolean language sql stable security definer set search_path = public as $$
  select case p_entity
    when 'promo' then exists (select 1 from home_promos p where p.id = p_id
      and ((p.active and p.starts_at <= now() and (p.ends_at is null or p.ends_at > now())) or app.is_master() or app.is_staff_of(p.franchise_id)))
    when 'notice' then exists (select 1 from notices n where n.id = p_id and (app.is_master() or app.is_staff_of(n.franchise_id)))
    when 'category' then exists (select 1 from categories c where c.id = p_id)
    when 'tier' then exists (select 1 from member_tiers t where t.id = p_id)
    when 'badge' then exists (select 1 from badges b where b.id = p_id)
    when 'country' then exists (select 1 from countries c where c.id = p_id)
    when 'franchise' then exists (select 1 from franchises f where f.id = p_id and not f.is_master and (app.is_master() or app.is_staff_of(f.id)))
    else false end
$$;

insert into translations (entity, entity_id, field, language_code, text_value) select 'franchise', id, 'body', 'th', btrim(invite_template_th) from franchises where btrim(coalesce(invite_template_th, '')) <> '';
create function app.franchise_thai_to_translations() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.sync_thai_translation('franchise', new.id, 'body', new.invite_template_th);
  return null;
end $$;
create trigger franchises_thai_sync after insert or update of invite_template_th on franchises for each row execute function app.franchise_thai_to_translations();
create trigger franchises_drop_translations after delete on franchises for each row execute function app.drop_translations('franchise');

create or replace function public.create_campaign(p_franchise uuid, p_name text, p_channel text, p_language text, p_template text, p_send_at timestamptz) returns uuid
language plpgsql security definer set search_path = public as $$
declare id uuid; nm text := btrim(coalesce(p_name, '')); tpl text := nullif(btrim(coalesce(p_template, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from franchises where franchises.id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if not app.campaign_staff(p_franchise) then raise exception 'not allowed'; end if;
  if char_length(nm) not between 1 and 80 then raise exception 'campaign name is missing or too long'; end if;
  if p_channel not in ('sms', 'line', 'email') then raise exception 'channel is not allowed'; end if;
  if p_language is null or not exists (select 1 from languages where code = p_language and active) then raise exception 'language is not allowed'; end if;
  if tpl is not null and char_length(tpl) > 400 then raise exception 'invite message is too long'; end if;
  insert into invite_campaigns (franchise_id, name, channel, language, template, send_at, created_by)
  values (p_franchise, nm, p_channel, p_language, tpl, coalesce(p_send_at, now()), auth.uid()) returning invite_campaigns.id into id;
  return id;
end $$;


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
      case when th then f.invite_template_th else f.invite_template_en end,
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
  if p_language = 'th' then
    if p_entity = 'promo' and p_field = 'title' then update home_promos set title_th = v_text where id = p_id;
    elsif p_entity = 'promo' then update home_promos set body_th = v_text where id = p_id;
    elsif p_entity = 'category' then
      if p_field = 'body' then update categories set disclaimer_th = v_text where id = p_id; end if;
    elsif p_entity = 'badge' then update badges set name_th = v_text where id = p_id;
    elsif p_entity = 'country' then update countries set name_th = v_text where id = p_id;
    elsif p_entity = 'franchise' then update franchises set invite_template_th = v_text where id = p_id;
    elsif p_entity = 'tier' then
      if p_field = 'title' then update member_tiers set name_th = v_text where id = p_id; else update member_tiers set benefits_th = v_text where id = p_id; end if;
    elsif p_field = 'title' then update notices set title_th = v_text where id = p_id;
    else update notices set body_th = v_text where id = p_id; end if;
  end if;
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
  if p_language = 'th' and p_entity not in ('category', 'tier', 'franchise') then raise exception 'Thai is still required: change it in the item itself'; end if;
  if p_language = 'th' and p_entity in ('badge', 'country') then raise exception 'Thai is still required: change it in the item itself'; end if;
  if p_language = 'th' and p_entity = 'tier' and p_field = 'title' then raise exception 'Thai is still required: change it in the item itself'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  if p_language = 'th' and p_entity = 'category' and p_field = 'body' then update categories set disclaimer_th = null where id = p_id; end if;
  if p_language = 'th' and p_entity = 'tier' and p_field = 'body' then update member_tiers set benefits_th = '' where id = p_id; end if;
  if p_language = 'th' and p_entity = 'franchise' then update franchises set invite_template_th = null where id = p_id; end if;
  return n > 0;
end $$;

-- The Franchise brand page: every language of the franchise's invite message, for the staff who may read it.
-- (The editor reads translations through public.read_translations, which asks can_read_translation; no new read function is needed.)
