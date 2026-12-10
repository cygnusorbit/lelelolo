-- 0008: device push tokens (Expo push). One row per device token; a token belongs to whoever signed in last on that device.
-- Apps never insert directly: they call register_push_token / unregister_push_token. Sending happens server-side (Edge Function, service key kept off the apps).
create table device_push_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  token text not null unique,
  platform text not null check (platform in ('ios', 'android')),
  app text not null check (app in ('customer', 'vendor')),
  created_at timestamptz not null default now(),
  last_seen_at timestamptz not null default now()
);
create index device_push_tokens_user on device_push_tokens (user_id);
alter table device_push_tokens enable row level security;
create policy push_tokens_own_read on device_push_tokens for select to authenticated using (user_id = auth.uid());
grant select on device_push_tokens to authenticated;

create function public.register_push_token(p_token text, p_platform text, p_app text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_token is null or p_token !~ '^(Expo|Exponent)PushToken\[.+\]$' then raise exception 'not an Expo push token'; end if;
  insert into device_push_tokens (user_id, token, platform, app) values (auth.uid(), p_token, p_platform, p_app)
  on conflict (token) do update set user_id = auth.uid(), platform = excluded.platform, app = excluded.app, last_seen_at = now();
end $$;

create function public.unregister_push_token(p_token text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from device_push_tokens where token = p_token and user_id = auth.uid();
end $$;

revoke all on function public.register_push_token(text, text, text) from public;
revoke all on function public.unregister_push_token(text) from public;
grant execute on function public.register_push_token(text, text, text) to authenticated;
grant execute on function public.unregister_push_token(text) to authenticated;
