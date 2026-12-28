-- 0096: Notification and push messages as templates (step 5e-1). Nothing is moved or dropped yet.
-- Pattern followed: 0085_app_wording.sql (own table, Master-only writes through functions, English is the base, a machine text never replaces a typed one).
-- A message is a template key (e.g. 'order.accepted') with an English title and body, and a title and body for every other language.
-- {name}-style placeholders are filled from the values stored with the notification, so a text never holds a person's data.
create table message_templates (
  key text primary key check (key ~ '^[a-z0-9_.-]{1,60}$'),
  title_en text not null check (char_length(title_en) between 1 and 120),
  body_en text not null default '' check (char_length(body_en) <= 300),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null
);
create table message_template_texts (
  key text not null references message_templates(key) on delete cascade on update cascade,
  language_code text not null references languages(code),
  title text not null check (char_length(title) between 1 and 120),
  body text not null default '' check (char_length(body) <= 300),
  source text not null default 'typed' check (source in ('typed', 'machine')),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  primary key (key, language_code),
  check (language_code <> 'en')
);
alter table message_templates enable row level security;
alter table message_template_texts enable row level security;
create policy message_templates_master_read on message_templates for select to authenticated using (app.is_master());
create policy message_template_texts_master_read on message_template_texts for select to authenticated using (app.is_master());
grant select on message_templates, message_template_texts to authenticated;
revoke insert, update, delete on message_templates, message_template_texts from anon, authenticated;

-- Master: creates or changes the English base of one message.
create function public.save_message_template(p_key text, p_title_en text, p_body_en text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change the messages'; end if;
  if p_key is null or p_key !~ '^[a-z0-9_.-]{1,60}$' then raise exception 'not a message key'; end if;
  if char_length(btrim(coalesce(p_title_en, ''))) not between 1 and 120 then raise exception 'write the title in English (1 to 120 letters)'; end if;
  if char_length(btrim(coalesce(p_body_en, ''))) > 300 then raise exception 'the text is longer than 300 letters'; end if;
  insert into message_templates (key, title_en, body_en, updated_by) values (p_key, btrim(p_title_en), btrim(coalesce(p_body_en, '')), auth.uid())
  on conflict (key) do update set title_en = excluded.title_en, body_en = excluded.body_en, updated_at = now(), updated_by = excluded.updated_by;
end $$;
revoke all on function public.save_message_template(text, text, text) from public, anon;
grant execute on function public.save_message_template(text, text, text) to authenticated;

-- Master: saves one language of a message. A machine text never replaces a typed one (returns false then).
create function public.save_message_text(p_key text, p_language text, p_title text, p_body text, p_source text default 'typed') returns boolean
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if not app.is_master() then raise exception 'only the master can change the messages'; end if;
  if p_source not in ('typed', 'machine') then raise exception 'the source must be typed or machine'; end if;
  if p_language is null or p_language = 'en' then raise exception 'English is the base text: change it in the message itself'; end if;
  if not exists (select 1 from languages where code = p_language and active) then raise exception 'unknown or switched-off language'; end if;
  if not exists (select 1 from message_templates where key = p_key) then raise exception 'message not found'; end if;
  if char_length(btrim(coalesce(p_title, ''))) not between 1 and 120 then raise exception 'the title must have 1 to 120 letters'; end if;
  if char_length(btrim(coalesce(p_body, ''))) > 300 then raise exception 'the text is longer than 300 letters'; end if;
  insert into message_template_texts (key, language_code, title, body, source, updated_by)
  values (p_key, p_language, btrim(p_title), btrim(coalesce(p_body, '')), p_source, auth.uid())
  on conflict (key, language_code) do update set title = excluded.title, body = excluded.body, source = excluded.source, updated_at = now(), updated_by = excluded.updated_by
    where not (p_source = 'machine' and message_template_texts.source = 'typed');
  get diagnostics n = row_count;
  return n > 0;
end $$;
revoke all on function public.save_message_text(text, text, text, text, text) from public, anon;
grant execute on function public.save_message_text(text, text, text, text, text) to authenticated;

-- Master: removes one language of a message; people then read English.
create function public.delete_message_text(p_key text, p_language text) returns boolean
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if not app.is_master() then raise exception 'only the master can change the messages'; end if;
  if p_language = 'en' then raise exception 'English is the base text: it cannot be removed'; end if;
  delete from message_template_texts where key = p_key and language_code = p_language;
  get diagnostics n = row_count;
  return n > 0;
end $$;
revoke all on function public.delete_message_text(text, text) from public, anon;
grant execute on function public.delete_message_text(text, text) to authenticated;

-- Server side: one message in one language, placeholders filled. A language that is off, or has no text, gives English. An unknown key gives no row.
create function app.render_message(p_key text, p_language text, p_params jsonb default '{}'::jsonb) returns table (title text, body text)
language plpgsql stable security definer set search_path = public as $$
declare t text; b text; r record;
begin
  select x.title, x.body into t, b from message_template_texts x
  where x.key = p_key and x.language_code = p_language and p_language <> 'en' and exists (select 1 from languages l where l.code = x.language_code and l.active);
  if not found then
    select m.title_en, m.body_en into t, b from message_templates m where m.key = p_key;
    if not found then return; end if;
  end if;
  for r in select e.key, e.value from jsonb_each_text(coalesce(p_params, '{}'::jsonb)) e loop
    t := replace(t, '{' || r.key || '}', r.value);
    b := replace(b, '{' || r.key || '}', r.value);
  end loop;
  title := t; body := b;
  return next;
end $$;
revoke all on function app.render_message(text, text, jsonb) from public, anon, authenticated;
