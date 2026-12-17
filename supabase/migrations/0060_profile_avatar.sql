-- A profile picture for everyone (customers too). The file is public and lives in the person's own folder of the avatars bucket.
alter table profiles add column avatar_path text;

do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('avatars', 'avatars', true) on conflict (id) do nothing;
    execute $p$create policy avatars_read on storage.objects for select to anon, authenticated using (bucket_id = 'avatars')$p$;
    execute $p$create policy avatars_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy avatars_update on storage.objects for update to authenticated
      using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
    execute $p$create policy avatars_delete on storage.objects for delete to authenticated
      using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text)$p$;
  end if;
end $$;

create function public.set_my_avatar(p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_path is not null and p_path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  perform set_config('app.allow_avatar', 'on', true);
  update profiles set avatar_path = p_path where id = auth.uid();
  if not found then raise exception 'profile not found'; end if;
end $$;
revoke all on function public.set_my_avatar(text) from public, anon;
grant execute on function public.set_my_avatar(text) to authenticated;

-- The path can only change through set_my_avatar, so the own-folder check cannot be skipped by writing the column directly.
create function app.guard_avatar() returns trigger language plpgsql as $$
begin
  if new.avatar_path is distinct from (case when tg_op = 'UPDATE' then old.avatar_path else null end) and coalesce(current_setting('app.allow_avatar', true), '') <> 'on' then
    raise exception 'use set_my_avatar to change a profile photo';
  end if;
  return new;
end $$;
create trigger profiles_guard_avatar before insert or update on profiles for each row execute function app.guard_avatar();
