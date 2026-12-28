-- Translations step 5c-1b: the Category name in any language (including Thai, which has no old column: it is an ordinary language here).
-- English stays in categories.name. A category now has two translated fields: 'title' (the name, up to 60 letters) and 'body' (the disclaimer, see 0086).
alter table translations drop constraint translations_category_body_only;
alter table translations add constraint translations_category_fields check (entity <> 'category' or field in ('title', 'body'));

-- Writes one translation (see 0080, 0086). Only the Thai DISCLAIMER has an old column to keep equal; a Thai name is just a translation.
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
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') then raise exception 'unknown field'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  if p_language = 'th' and p_entity <> 'category' then raise exception 'Thai is still required: change it in the item itself'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  if p_language = 'th' and p_entity = 'category' and p_field = 'body' then update categories set disclaimer_th = null where id = p_id; end if;
  return n > 0;
end $$;

-- The apps: every category name in one language (English, unknown and switched-off languages give nothing; a category with no name here keeps its English name).
create function public.my_category_names(p_language text) returns table (entity_id uuid, field text, text_value text)
language sql stable security definer set search_path = public as $$
  select t.entity_id, t.field, t.text_value
  from translations t
  where t.entity = 'category' and t.field = 'title' and p_language <> 'en' and t.language_code = p_language
    and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.my_category_names(text) from public;
grant execute on function public.my_category_names(text) to anon, authenticated;
