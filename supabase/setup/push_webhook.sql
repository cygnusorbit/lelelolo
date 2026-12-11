-- Per-project setup for push (run once in each Supabase project, TEST first). Not part of the numbered migrations because it needs
-- pg_net and Vault (not in the in-process test database) and holds this project's own URL: replace the URL below for another project.
-- The shared secret is made INSIDE the database (Vault) and read by the trigger and, through get_push_secret(), by the send-push function.
-- Nobody types it anywhere and it is never shown.
create extension if not exists pg_net with schema extensions;

select vault.create_secret(encode(extensions.gen_random_bytes(24), 'hex'), 'push_send_secret', 'shared by the push_outbox trigger and the send-push function')
where not exists (select 1 from vault.secrets where name = 'push_send_secret');

create or replace function public.get_push_secret() returns text language sql security definer set search_path = '' as
$$ select decrypted_secret from vault.decrypted_secrets where name = 'push_send_secret' $$;
revoke all on function public.get_push_secret() from public, anon, authenticated;
grant execute on function public.get_push_secret() to service_role;

create or replace function app.push_outbox_webhook() returns trigger language plpgsql security definer set search_path = '' as $$
declare sec text;
begin
  select decrypted_secret into sec from vault.decrypted_secrets where name = 'push_send_secret';
  perform net.http_post(
    url := 'https://yhhiizesuzhtzbvhczgt.supabase.co/functions/v1/send-push',
    headers := jsonb_build_object('content-type', 'application/json', 'x-push-secret', sec),
    body := jsonb_build_object('record', to_jsonb(new))
  );
  return null;
end $$;
revoke all on function app.push_outbox_webhook() from public, anon, authenticated;

drop trigger if exists push_outbox_send on public.push_outbox;
create trigger push_outbox_send after insert on public.push_outbox for each row execute function app.push_outbox_webhook();
