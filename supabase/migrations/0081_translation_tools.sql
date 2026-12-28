-- Translations step 3a: what the editor needs from the database.
-- 1) Any language code in the translation cache (not only en and th). 2) The languages an item may be written in. 3) Removing a translation.
alter table text_translations drop constraint text_translations_target_lang_check;
alter table text_translations add constraint text_translations_target_lang_check check (target_lang ~ '^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$');

-- The languages to offer in the editor for an item of this franchise: the languages its Country offers, in the Master's order.
-- For an item that belongs to everyone (franchise null), or a franchise with no Country yet, every language the Master has switched on.
create function public.languages_for_franchise(p_franchise uuid) returns table (code text, name_en text, native_name text, right_to_left boolean, "position" integer)
language sql stable security definer set search_path = public as $$
  select l.code, l.name_en, l.native_name, l.right_to_left, l.position
  from languages l
  where l.active and (
    p_franchise is null
    or not exists (select 1 from franchises f where f.id = p_franchise and f.country_id is not null)
    or exists (select 1 from franchises f join country_languages cl on cl.country_id = f.country_id where f.id = p_franchise and cl.language_code = l.code)
  )
  order by l.position, l.code
$$;
revoke all on function public.languages_for_franchise(uuid) from public, anon;
grant execute on function public.languages_for_franchise(uuid) to authenticated;

-- Removes one translation (the text goes; the item stays). English is the base text and Thai is still required in the item itself until the old Thai columns are dropped.
-- Returns true when a translation was removed.
create function public.delete_translation(p_entity text, p_id uuid, p_field text, p_language text) returns boolean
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
  else
    raise exception 'unknown item type';
  end if;
  if p_field is null or p_field not in ('title', 'body') then raise exception 'unknown field'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  if p_language = 'th' then raise exception 'Thai is still required: change it in the item itself'; end if;
  delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = p_language;
  get diagnostics n = row_count;
  return n > 0;
end $$;
revoke all on function public.delete_translation(text, uuid, text, text) from public, anon;
grant execute on function public.delete_translation(text, uuid, text, text) to authenticated;
