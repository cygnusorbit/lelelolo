-- Translations step 5b: the wording of the apps (buttons, labels, messages) in any language the Master switched on.
-- English is the base and lives in the apps' code. Thai also lives in the code. Every other language, and any correction to Thai, lives here,
-- so a new language needs no new app release. A key with no text here falls back to the code (Thai) and then to English.
create table app_texts (
  key text not null check (key ~ '^[A-Za-z0-9_.-]{1,80}$'),
  language_code text not null references languages(code),
  text_value text not null check (char_length(text_value) between 1 and 500),
  source text not null default 'typed' check (source in ('typed', 'machine')),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  primary key (key, language_code),
  check (language_code <> 'en')
);
alter table app_texts enable row level security;
create policy app_texts_master_read on app_texts for select to authenticated using (app.is_master());
grant select on app_texts to authenticated;
revoke insert, update, delete on app_texts from anon, authenticated;

-- Master: saves one text. A machine text never replaces a typed one (returns false then). Returns true when something was written.
create function public.save_app_text(p_key text, p_language text, p_text text, p_source text default 'typed') returns boolean
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if not app.is_master() then raise exception 'only the master can change the app wording'; end if;
  if p_source not in ('typed', 'machine') then raise exception 'the source must be typed or machine'; end if;
  if p_language is null or p_language = 'en' then raise exception 'English is the base text of the apps: change it in the code'; end if;
  if not exists (select 1 from languages where code = p_language and active) then raise exception 'unknown or switched-off language'; end if;
  if p_key is null or p_key !~ '^[A-Za-z0-9_.-]{1,80}$' then raise exception 'not a text key'; end if;
  if p_text is null or char_length(btrim(p_text)) not between 1 and 500 then raise exception 'the text must have 1 to 500 characters'; end if;
  insert into app_texts (key, language_code, text_value, source, updated_by) values (p_key, p_language, btrim(p_text), p_source, auth.uid())
  on conflict (key, language_code) do update set text_value = excluded.text_value, source = excluded.source, updated_at = now(), updated_by = excluded.updated_by
    where not (p_source = 'machine' and app_texts.source = 'typed');
  get diagnostics n = row_count;
  return n > 0;
end $$;
revoke all on function public.save_app_text(text, text, text, text) from public, anon;
grant execute on function public.save_app_text(text, text, text, text) to authenticated;

-- Master: removes one text, so the app falls back to the code (Thai) or English.
create function public.delete_app_text(p_key text, p_language text) returns boolean
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if not app.is_master() then raise exception 'only the master can change the app wording'; end if;
  delete from app_texts where key = p_key and language_code = p_language;
  get diagnostics n = row_count;
  return n > 0;
end $$;
revoke all on function public.delete_app_text(text, text) from public, anon;
grant execute on function public.delete_app_text(text, text) to authenticated;

-- The apps: every text of one switched-on language, and a version that changes whenever any of them does (so a phone downloads only after a change).
create function public.app_texts_for(p_language text) returns table (key text, text_value text)
language sql stable security definer set search_path = public as $$
  select t.key, t.text_value from app_texts t
  where t.language_code = p_language and p_language <> 'en' and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.app_texts_for(text) from public;
grant execute on function public.app_texts_for(text) to anon, authenticated;

create function public.app_texts_version(p_language text) returns text
language sql stable security definer set search_path = public as $$
  select count(*)::text || '-' || coalesce(max(extract(epoch from t.updated_at))::text, '0')
  from app_texts t
  where t.language_code = p_language and p_language <> 'en' and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.app_texts_version(text) from public;
grant execute on function public.app_texts_version(text) to anon, authenticated;
