-- Translations step 5c-1a: the Category disclaimer in any language.
-- English stays in categories.disclaimer_en. Thai is kept in categories.disclaimer_th AND in translations until the old column is dropped (step 5d), like Promos and Notices.
-- A category has one translated field: 'body' (the disclaimer). Only the Master writes it (the same rule as set_category_requirements).
alter table translations drop constraint translations_entity_check;
alter table translations add constraint translations_entity_check check (entity in ('promo', 'notice', 'category'));
-- A category disclaimer may be 500 letters (the column allowed 300); the item-specific limit is app.translation_limit.
alter table translations drop constraint translations_text_value_check;
alter table translations add constraint translations_text_value_check check (char_length(btrim(text_value)) between 1 and 500);
alter table translations add constraint translations_category_body_only check (entity <> 'category' or field = 'body');

-- Everyone can read a category (and so its disclaimer), so everyone can read its translations.
create or replace function app.can_read_translation(p_entity text, p_id uuid) returns boolean language sql stable security definer set search_path = public as $$
  select case p_entity
    when 'promo' then exists (select 1 from home_promos p where p.id = p_id
      and ((p.active and p.starts_at <= now() and (p.ends_at is null or p.ends_at > now())) or app.is_master() or app.is_staff_of(p.franchise_id)))
    when 'notice' then exists (select 1 from notices n where n.id = p_id and (app.is_master() or app.is_staff_of(n.franchise_id)))
    when 'category' then exists (select 1 from categories c where c.id = p_id)
    else false end
$$;

create or replace function app.translation_limit(p_entity text, p_field text) returns integer language sql immutable as
$$ select case when p_entity = 'category' and p_field = 'body' then 500 when p_field = 'title' then 60 when p_entity = 'promo' then 160 else 300 end $$;

-- Existing Thai disclaimers move across without loss, and stay equal both ways.
insert into translations (entity, entity_id, field, language_code, text_value) select 'category', id, 'body', 'th', btrim(disclaimer_th) from categories where btrim(coalesce(disclaimer_th, '')) <> '';
create function app.category_thai_to_translations() returns trigger language plpgsql as $$
begin
  perform app.sync_thai_translation('category', new.id, 'body', new.disclaimer_th);
  return null;
end $$;
create trigger categories_thai_sync after insert or update of disclaimer_th on categories for each row execute function app.category_thai_to_translations();
create trigger categories_drop_translations after delete on categories for each row execute function app.drop_translations('category');

-- Writes one translation (see 0080). New: the 'category' item type, Master only, field 'body' only.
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
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') or (p_entity = 'category' and p_field <> 'body') then raise exception 'unknown field'; end if;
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
    elsif p_entity = 'category' then update categories set disclaimer_th = v_text where id = p_id;
    elsif p_field = 'title' then update notices set title_th = v_text where id = p_id;
    else update notices set body_th = v_text where id = p_id; end if;
  end if;
  return true;
end $$;

-- Removes one translation (see 0081). New: a Category's Thai disclaimer is optional, so it may be removed (the old column is cleared too).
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
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') or (p_entity = 'category' and p_field <> 'body') then raise exception 'unknown field'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  if p_language = 'th' and p_entity <> 'category' then raise exception 'Thai is still required: change it in the item itself'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  if p_language = 'th' then update categories set disclaimer_th = null where id = p_id; end if;
  return n > 0;
end $$;

-- The apps: the disclaimers of the given categories in one language (English and unknown or switched-off languages give nothing).
create function public.my_category_disclaimers(p_ids uuid[], p_language text) returns table (entity_id uuid, field text, text_value text)
language sql stable security definer set search_path = public as $$
  select t.entity_id, t.field, t.text_value
  from translations t
  where t.entity = 'category' and p_language <> 'en' and t.language_code = p_language
    and t.entity_id = any(coalesce(p_ids, '{}'::uuid[]))
    and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.my_category_disclaimers(uuid[], text) from public;
grant execute on function public.my_category_disclaimers(uuid[], text) to anon, authenticated;
