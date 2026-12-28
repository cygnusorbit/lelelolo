-- Languages as data (phase 1 of Languages and Translations). The Master keeps one list of languages and chooses, per Country, which ones that Country offers.
-- Before this, a Country's default language was limited to 'en' or 'th' by a check; now it must be a language in the list, so adding a language is a row, not a code change.
-- This migration does not change what the apps show: app wording still exists only in English and Thai (a later phase), and typed texts are not touched yet.
create table languages (
  code text primary key check (code ~ '^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$'),
  name_en text not null check (char_length(name_en) between 1 and 60),
  native_name text not null check (char_length(native_name) between 1 and 60),
  right_to_left boolean not null default false,
  active boolean not null default true,
  position integer not null default 100 check (position between 0 and 9999),
  created_at timestamptz not null default now()
);
insert into languages (code, name_en, native_name, position) values ('en', 'English', 'English', 10), ('th', 'Thai', 'ไทย', 20);
alter table languages enable row level security;
create policy languages_read on languages for select to anon, authenticated using (true);
grant select on languages to anon, authenticated;

alter table countries drop constraint countries_default_language_check;
alter table countries add constraint countries_default_language_fkey foreign key (default_language) references languages(code);

create table country_languages (
  country_id uuid not null references countries(id) on delete cascade,
  language_code text not null references languages(code),
  position integer not null check (position between 0 and 9999),
  primary key (country_id, language_code)
);
-- Every existing Country offers its default language and English.
insert into country_languages (country_id, language_code, position)
select id, default_language, 0 from countries;
insert into country_languages (country_id, language_code, position)
select id, 'en', 1 from countries where default_language <> 'en';
alter table country_languages enable row level security;
create policy country_languages_read on country_languages for select to anon, authenticated using (true);
grant select on country_languages to anon, authenticated;

-- Add a language or change one (name, direction, order, on or off). Only the Master. A language a Country still offers cannot be switched off.
create function public.set_language(p_code text, p_name_en text, p_native_name text, p_right_to_left boolean, p_active boolean, p_position integer) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change languages'; end if;
  if p_code is null or p_code !~ '^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$' then raise exception 'language code must look like en, th or zh-Hant'; end if;
  if p_name_en is null or char_length(trim(p_name_en)) not between 1 and 60 or p_native_name is null or char_length(trim(p_native_name)) not between 1 and 60 then raise exception 'language names must be 1 to 60 letters'; end if;
  if p_position is null or p_position not between 0 and 9999 then raise exception 'language order must be between 0 and 9999'; end if;
  if not coalesce(p_active, true) and exists (select 1 from country_languages where language_code = p_code) then
    raise exception 'a Country still offers this language: remove it from the Country first';
  end if;
  insert into languages (code, name_en, native_name, right_to_left, active, position)
  values (p_code, trim(p_name_en), trim(p_native_name), coalesce(p_right_to_left, false), coalesce(p_active, true), p_position)
  on conflict (code) do update set name_en = excluded.name_en, native_name = excluded.native_name, right_to_left = excluded.right_to_left, active = excluded.active, position = excluded.position;
end $$;
revoke all on function public.set_language(text, text, text, boolean, boolean, integer) from public, anon;
grant execute on function public.set_language(text, text, text, boolean, boolean, integer) to authenticated;

-- The languages one Country offers, in the order given. Only active languages; the Country's default language must be one of them.
create function public.set_country_languages(p_country uuid, p_codes text[]) returns void
language plpgsql security definer set search_path = public as $$
declare dflt text;
begin
  if not app.is_master() then raise exception 'only the master can set the languages of a country'; end if;
  select default_language into dflt from countries where id = p_country;
  if not found then raise exception 'country not found'; end if;
  if p_codes is null or cardinality(p_codes) = 0 then raise exception 'a country needs at least one language'; end if;
  if (select count(distinct c) from unnest(p_codes) c) <> cardinality(p_codes) then raise exception 'a language is listed twice'; end if;
  if exists (select 1 from unnest(p_codes) c where not exists (select 1 from languages l where l.code = c and l.active)) then raise exception 'every language must exist and be switched on'; end if;
  if not (dflt = any(p_codes)) then raise exception 'the default language of the country must be in the list'; end if;
  delete from country_languages where country_id = p_country;
  insert into country_languages (country_id, language_code, position) select p_country, c, (i - 1)::int from unnest(p_codes) with ordinality as t(c, i);
end $$;
revoke all on function public.set_country_languages(uuid, text[]) from public, anon;
grant execute on function public.set_country_languages(uuid, text[]) to authenticated;
