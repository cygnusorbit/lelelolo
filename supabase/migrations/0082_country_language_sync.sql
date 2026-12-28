-- A new Country offers its default language and English, and a changed default language is added to the Country's list.
-- Before this, a Country added on the website had no languages at all, so the editors showed none.
create or replace function app.sync_country_languages() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    insert into country_languages (country_id, language_code, position) values (new.id, new.default_language, 0) on conflict do nothing;
    insert into country_languages (country_id, language_code, position) values (new.id, 'en', 1) on conflict do nothing;
  else
    insert into country_languages (country_id, language_code, position)
    select new.id, new.default_language, coalesce((select max(position) + 1 from country_languages where country_id = new.id), 0)
    on conflict do nothing;
  end if;
  return new;
end $$;
revoke all on function app.sync_country_languages() from public, anon, authenticated;

create trigger countries_language_sync_insert after insert on countries for each row execute function app.sync_country_languages();
create trigger countries_language_sync_update after update of default_language on countries for each row when (old.default_language is distinct from new.default_language) execute function app.sync_country_languages();

-- Countries that were added before this fix.
insert into country_languages (country_id, language_code, position)
select c.id, c.default_language, 0 from countries c where not exists (select 1 from country_languages cl where cl.country_id = c.id and cl.language_code = c.default_language)
on conflict do nothing;
