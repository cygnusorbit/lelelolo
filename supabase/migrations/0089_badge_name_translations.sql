-- Translations step 5c-3: Badge names in any language.
-- English stays in badges.name_en. Thai is kept in name_th AND in translations until the old column is dropped (step 5d).
-- A badge has one translated field: 'title' (the name, 40 letters). Only the Master writes it.
alter table badges add column id uuid not null default gen_random_uuid();
create unique index badges_id_key on badges (id);

alter table translations drop constraint translations_entity_check;
alter table translations add constraint translations_entity_check check (entity in ('promo', 'notice', 'category', 'tier', 'badge'));
alter table translations add constraint translations_badge_fields check (entity <> 'badge' or field = 'title');

create or replace function app.can_read_translation(p_entity text, p_id uuid) returns boolean language sql stable security definer set search_path = public as $$
  select case p_entity
    when 'promo' then exists (select 1 from home_promos p where p.id = p_id
      and ((p.active and p.starts_at <= now() and (p.ends_at is null or p.ends_at > now())) or app.is_master() or app.is_staff_of(p.franchise_id)))
    when 'notice' then exists (select 1 from notices n where n.id = p_id and (app.is_master() or app.is_staff_of(n.franchise_id)))
    when 'category' then exists (select 1 from categories c where c.id = p_id)
    when 'tier' then exists (select 1 from member_tiers t where t.id = p_id)
    when 'badge' then exists (select 1 from badges b where b.id = p_id)
    else false end
$$;

create or replace function app.translation_limit(p_entity text, p_field text) returns integer language sql immutable as
$$ select case when p_entity = 'category' and p_field = 'body' then 500 when p_entity = 'tier' and p_field = 'title' then 30 when p_entity = 'tier' then 600
  when p_entity = 'badge' then 40
  when p_field = 'title' then 60 when p_entity = 'promo' then 160 else 300 end $$;

insert into translations (entity, entity_id, field, language_code, text_value) select 'badge', id, 'title', 'th', btrim(name_th) from badges where btrim(name_th) <> '';
create function app.badge_thai_to_translations() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.sync_thai_translation('badge', new.id, 'title', new.name_th);
  return null;
end $$;
-- FIX for 0080, 0086 and 0088: these trigger functions ran as the signed-in person, who may not call app.sync_thai_translation.
-- A Master saving a Thai text from the website would have been refused. They now run as their owner, like app.drop_translations.
alter function app.promo_thai_to_translations() security definer set search_path = public;
alter function app.notice_thai_to_translations() security definer set search_path = public;
alter function app.category_thai_to_translations() security definer set search_path = public;
alter function app.tier_thai_to_translations() security definer set search_path = public;
create trigger badges_thai_sync after insert or update of name_th on badges for each row execute function app.badge_thai_to_translations();
create trigger badges_drop_translations after delete on badges for each row execute function app.drop_translations('badge');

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
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') then raise exception 'unknown field'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  if p_language = 'th' and p_entity not in ('category', 'tier') then raise exception 'Thai is still required: change it in the item itself'; end if;
  if p_language = 'th' and p_entity = 'badge' then raise exception 'Thai is still required: change it in the item itself'; end if;
  if p_language = 'th' and p_entity = 'tier' and p_field = 'title' then raise exception 'Thai is still required: change it in the item itself'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  if p_language = 'th' and p_entity = 'category' and p_field = 'body' then update categories set disclaimer_th = null where id = p_id; end if;
  if p_language = 'th' and p_entity = 'tier' and p_field = 'body' then update member_tiers set benefits_th = '' where id = p_id; end if;
  return n > 0;
end $$;

-- The apps: every active badge name in one language, found by badge id (English and unknown / switched-off languages give nothing).
create function public.my_badge_names(p_language text) returns table (entity_id uuid, field text, text_value text)
language sql stable security definer set search_path = public as $$
  select t.entity_id, t.field, t.text_value
  from translations t
  where t.entity = 'badge' and p_language <> 'en' and t.language_code = p_language
    and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.my_badge_names(text) from public;
grant execute on function public.my_badge_names(text) to anon, authenticated;
