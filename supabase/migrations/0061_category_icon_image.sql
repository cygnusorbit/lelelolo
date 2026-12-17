-- The Master can upload a picture for a category. The apps draw it in place of the built-in icon; with no picture they use the icon as before.
alter table categories add column icon_path text;
grant select (icon_path) on categories to anon, authenticated;

do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('category-icons', 'category-icons', true) on conflict (id) do nothing;
    execute $p$create policy category_icons_read on storage.objects for select to anon, authenticated using (bucket_id = 'category-icons')$p$;
    execute $p$create policy category_icons_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'category-icons' and app.is_master())$p$;
    execute $p$create policy category_icons_update on storage.objects for update to authenticated
      using (bucket_id = 'category-icons' and app.is_master())$p$;
    execute $p$create policy category_icons_delete on storage.objects for delete to authenticated
      using (bucket_id = 'category-icons' and app.is_master())$p$;
  end if;
end $$;

create function public.set_category_icon_image(p_category uuid, p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can set a category picture'; end if;
  if p_path is not null and p_path !~ ('^' || p_category::text || '/icon-[0-9]{10,16}\.(png|jpg|webp)$') then raise exception 'invalid picture path'; end if;
  perform set_config('app.allow_category_icon', 'on', true);
  update categories set icon_path = p_path where id = p_category;
  if not found then raise exception 'category not found'; end if;
end $$;
revoke all on function public.set_category_icon_image(uuid, text) from public, anon;
grant execute on function public.set_category_icon_image(uuid, text) to authenticated;

-- The path can only change through set_category_icon_image, so its format check cannot be skipped by writing the column directly.
create function app.guard_category_icon() returns trigger language plpgsql as $$
begin
  if new.icon_path is distinct from (case when tg_op = 'UPDATE' then old.icon_path else null end) and coalesce(current_setting('app.allow_category_icon', true), '') <> 'on' then
    raise exception 'use set_category_icon_image to change a category picture';
  end if;
  return new;
end $$;
create trigger categories_guard_icon before insert or update on categories for each row execute function app.guard_category_icon();
