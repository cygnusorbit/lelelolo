-- Step 5f: the Master chooses the translation service and saves its key in the admin area (page "Translation service").
-- Keys are stored encrypted in Supabase Vault. The website and the apps can never read a key back: only a Master-only status (set or not, last 4 letters)
-- and a server-only function that the translate Edge Functions call with the service role.

create table translation_services (
  service text primary key check (service in ('claude', 'openai')),
  model text not null check (model ~ '^[A-Za-z0-9._:-]{1,80}$'),
  vault_secret_id uuid,
  key_last4 text,
  active boolean not null default false,
  updated_at timestamptz not null default now()
);
create unique index translation_services_one_active on translation_services (active) where active;
alter table translation_services enable row level security;
revoke all on translation_services from anon, authenticated;
insert into translation_services (service, model, active) values ('claude', 'claude-haiku-5-5', true), ('openai', 'gpt-4o-mini', false);

create function public.translation_status() returns table (service text, model text, key_set boolean, key_last4 text, active boolean)
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can see this'; end if;
  return query select t.service, t.model, t.vault_secret_id is not null, t.key_last4, t.active from translation_services t order by t.service;
end $$;

create function public.save_translation_key(p_service text, p_key text) returns void
language plpgsql security definer set search_path = public as $$
declare k text := btrim(coalesce(p_key, '')); sid uuid;
begin
  if not app.is_master() then raise exception 'only the master account can save a key'; end if;
  if not exists (select 1 from translation_services where service = p_service) then raise exception 'unknown service'; end if;
  if k !~ '^[A-Za-z0-9_.-]{20,255}$' then raise exception 'that does not look like a key'; end if;
  select vault_secret_id into sid from translation_services where service = p_service;
  if sid is null then sid := vault.create_secret(k, 'translation_key_' || p_service, 'Translation service key');
  else perform vault.update_secret(sid, k); end if;
  update translation_services set vault_secret_id = sid, key_last4 = right(k, 4), updated_at = now() where service = p_service;
end $$;

create function public.remove_translation_key(p_service text) returns void
language plpgsql security definer set search_path = public as $$
declare sid uuid;
begin
  if not app.is_master() then raise exception 'only the master account can remove a key'; end if;
  if not exists (select 1 from translation_services where service = p_service) then raise exception 'unknown service'; end if;
  select vault_secret_id into sid from translation_services where service = p_service;
  if sid is not null then delete from vault.secrets where id = sid; end if;
  update translation_services set vault_secret_id = null, key_last4 = null, updated_at = now() where service = p_service;
end $$;

-- Makes one service the active one, and may change its model name.
create function public.set_translation_service(p_service text, p_model text default null) returns void
language plpgsql security definer set search_path = public as $$
declare m text := nullif(btrim(coalesce(p_model, '')), '');
begin
  if not app.is_master() then raise exception 'only the master account can choose the service'; end if;
  if not exists (select 1 from translation_services where service = p_service) then raise exception 'unknown service'; end if;
  if m is not null and m !~ '^[A-Za-z0-9._:-]{1,80}$' then raise exception 'that model name is not valid'; end if;
  update translation_services set active = false where active and service <> p_service;
  update translation_services set active = true, model = coalesce(m, model), updated_at = now() where service = p_service;
end $$;

-- For the translate Edge Functions only (the service role): the active service, its model and its key; null when no key is saved.
create function public.ai_service_for_server() returns jsonb
language plpgsql security definer set search_path = public as $$
declare r translation_services; k text;
begin
  select * into r from translation_services where active;
  if r.service is null or r.vault_secret_id is null then return null; end if;
  select d.decrypted_secret into k from vault.decrypted_secrets d where d.id = r.vault_secret_id;
  if k is null then return null; end if;
  return jsonb_build_object('service', r.service, 'model', r.model, 'key', k);
end $$;

revoke all on function public.translation_status() from public, anon;
revoke all on function public.save_translation_key(text, text) from public, anon;
revoke all on function public.remove_translation_key(text) from public, anon;
revoke all on function public.set_translation_service(text, text) from public, anon;
revoke all on function public.ai_service_for_server() from public, anon, authenticated;
grant execute on function public.translation_status() to authenticated;
grant execute on function public.save_translation_key(text, text) to authenticated;
grant execute on function public.remove_translation_key(text) to authenticated;
grant execute on function public.set_translation_service(text, text) to authenticated;
grant execute on function public.ai_service_for_server() to service_role;
