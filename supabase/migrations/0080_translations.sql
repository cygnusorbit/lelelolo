-- Translations (step 2 of 5 of Languages and Translations): the text of an item in any language, one row per item, field and language.
-- English stays in the item's own columns (title_en, body_en) as the base text; every other language lives here. Thai is still ALSO kept in the old title_th / body_th columns
-- and the two are kept equal both ways until the old columns are dropped (last step), so nothing that reads them today changes.
-- This step covers Promos (home_promos) and Notices (notices). Other items follow one table at a time.
create table translations (
  entity text not null check (entity in ('promo', 'notice')),
  entity_id uuid not null,
  field text not null check (field in ('title', 'body')),
  language_code text not null references languages(code),
  text_value text not null check (char_length(btrim(text_value)) between 1 and 300),
  source text not null default 'typed' check (source in ('typed', 'machine')),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  primary key (entity, entity_id, field, language_code),
  constraint translations_not_english check (language_code <> 'en')
);
create index translations_entity_idx on translations (entity, entity_id);
alter table translations enable row level security;
-- Whoever can see the item can see its translations: a promo that is live (or any promo to the Master and its Franchise staff), a notice only to the Master and the staff who may send it.
-- A function (not a sub-select in the policy) so that visitors without table rights on notices do not get an error.
create function app.can_read_translation(p_entity text, p_id uuid) returns boolean language sql stable security definer set search_path = public as $$
  select case p_entity
    when 'promo' then exists (select 1 from home_promos p where p.id = p_id
      and ((p.active and p.starts_at <= now() and (p.ends_at is null or p.ends_at > now())) or app.is_master() or app.is_staff_of(p.franchise_id)))
    when 'notice' then exists (select 1 from notices n where n.id = p_id and (app.is_master() or app.is_staff_of(n.franchise_id)))
    else false end
$$;
grant execute on function app.can_read_translation(text, uuid) to anon, authenticated;
create policy translations_read on translations for select to anon, authenticated using (app.can_read_translation(entity, entity_id));
grant select on translations to anon, authenticated;
revoke insert, update, delete on translations from anon, authenticated;

-- The longest text each field may hold (the same limits as the item's own columns).
create function app.translation_limit(p_entity text, p_field text) returns integer language sql immutable as
$$ select case when p_field = 'title' then 60 when p_entity = 'promo' then 160 else 300 end $$;

-- Keeps the old Thai column and the Thai translation equal. Never changes who wrote it or whether it was typed.
create function app.sync_thai_translation(p_entity text, p_id uuid, p_field text, p_value text) returns void language plpgsql security definer set search_path = public as $$
begin
  if btrim(coalesce(p_value, '')) = '' then
    delete from translations where entity = p_entity and entity_id = p_id and field = p_field and language_code = 'th';
  else
    insert into translations (entity, entity_id, field, language_code, text_value, source) values (p_entity, p_id, p_field, 'th', btrim(p_value), 'typed')
    on conflict (entity, entity_id, field, language_code) do update set text_value = excluded.text_value, source = 'typed', updated_at = now()
      where translations.text_value is distinct from excluded.text_value;
  end if;
end $$;
revoke all on function app.sync_thai_translation(text, uuid, text, text) from public, anon, authenticated;

-- Existing Thai texts move across without loss.
insert into translations (entity, entity_id, field, language_code, text_value) select 'promo', id, 'title', 'th', btrim(title_th) from home_promos where btrim(title_th) <> '';
insert into translations (entity, entity_id, field, language_code, text_value) select 'promo', id, 'body', 'th', btrim(body_th) from home_promos where btrim(body_th) <> '';
insert into translations (entity, entity_id, field, language_code, text_value) select 'notice', id, 'title', 'th', btrim(title_th) from notices where btrim(title_th) <> '';
insert into translations (entity, entity_id, field, language_code, text_value) select 'notice', id, 'body', 'th', btrim(body_th) from notices where btrim(body_th) <> '';

create function app.promo_thai_to_translations() returns trigger language plpgsql as $$
begin
  perform app.sync_thai_translation('promo', new.id, 'title', new.title_th);
  perform app.sync_thai_translation('promo', new.id, 'body', new.body_th);
  return null;
end $$;
create trigger home_promos_thai_sync after insert or update of title_th, body_th on home_promos for each row execute function app.promo_thai_to_translations();
create function app.notice_thai_to_translations() returns trigger language plpgsql as $$
begin
  perform app.sync_thai_translation('notice', new.id, 'title', new.title_th);
  perform app.sync_thai_translation('notice', new.id, 'body', new.body_th);
  return null;
end $$;
create trigger notices_thai_sync after insert or update of title_th, body_th on notices for each row execute function app.notice_thai_to_translations();

-- An item's translations go when the item goes.
create function app.drop_translations() returns trigger language plpgsql security definer set search_path = public as $$
begin
  delete from translations where entity = tg_argv[0] and entity_id = old.id;
  return null;
end $$;
create trigger home_promos_drop_translations after delete on home_promos for each row execute function app.drop_translations('promo');
create trigger notices_drop_translations after delete on notices for each row execute function app.drop_translations('notice');
revoke all on function app.drop_translations() from public, anon, authenticated;

-- Writes one translation. Returns true when it wrote, false when it left a typed text alone (a machine translation never replaces typed text).
-- English is the base text and is edited in the item itself. Thai is also written to the old Thai column so both stay equal.
create function public.save_translation(p_entity text, p_id uuid, p_field text, p_language text, p_text text, p_source text) returns boolean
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
    elsif p_field = 'title' then update notices set title_th = v_text where id = p_id;
    else update notices set body_th = v_text where id = p_id; end if;
  end if;
  return true;
end $$;
revoke all on function public.save_translation(text, uuid, text, text, text, text) from public, anon;
grant execute on function public.save_translation(text, uuid, text, text, text, text) to authenticated;
