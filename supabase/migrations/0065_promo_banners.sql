-- Banners: a Promo can carry a picture (English, and optionally Thai) and sit in the big Hero spot at the top of Home or in the Promo carousel.
-- The Master edits promos for everyone; franchise staff edit their own franchise's. Same rule for the pictures.
alter table home_promos
  add column picture_en_path text,
  add column picture_th_path text,
  add column placement text not null default 'promo' check (placement in ('promo', 'hero'));

do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('promo-pictures', 'promo-pictures', true) on conflict (id) do nothing;
    execute $p$create policy promo_pictures_read on storage.objects for select to anon, authenticated using (bucket_id = 'promo-pictures')$p$;
    execute $p$create policy promo_pictures_insert on storage.objects for insert to authenticated
      with check (bucket_id = 'promo-pictures' and (app.is_master() or exists (select 1 from profiles p where p.id = auth.uid() and p.role = 'franchise')))$p$;
    execute $p$create policy promo_pictures_update on storage.objects for update to authenticated
      using (bucket_id = 'promo-pictures' and (app.is_master() or exists (select 1 from profiles p where p.id = auth.uid() and p.role = 'franchise')))$p$;
    execute $p$create policy promo_pictures_delete on storage.objects for delete to authenticated
      using (bucket_id = 'promo-pictures' and (app.is_master() or exists (select 1 from profiles p where p.id = auth.uid() and p.role = 'franchise')))$p$;
  end if;
end $$;

create function public.set_promo_picture(p_promo uuid, p_lang text, p_path text) returns void language plpgsql security definer set search_path = public as $$
declare v_fid uuid;
begin
  select franchise_id into v_fid from home_promos where id = p_promo;
  if not found then raise exception 'promo not found'; end if;
  if not app.can_edit_promo(v_fid) then raise exception 'not allowed'; end if;
  if p_lang not in ('en', 'th') then raise exception 'unknown language'; end if;
  if p_path is not null and p_path !~ ('^' || p_promo::text || '/' || p_lang || '-[0-9]{10,16}\.(png|jpg|webp)$') then raise exception 'invalid picture path'; end if;
  perform set_config('app.allow_promo_picture', 'on', true);
  if p_lang = 'en' then update home_promos set picture_en_path = p_path, updated_by = auth.uid() where id = p_promo;
  else update home_promos set picture_th_path = p_path, updated_by = auth.uid() where id = p_promo; end if;
end $$;
revoke all on function public.set_promo_picture(uuid, text, text) from public, anon;
grant execute on function public.set_promo_picture(uuid, text, text) to authenticated;

create function public.set_promo_placement(p_promo uuid, p_placement text) returns void language plpgsql security definer set search_path = public as $$
declare v_fid uuid;
begin
  select franchise_id into v_fid from home_promos where id = p_promo;
  if not found then raise exception 'promo not found'; end if;
  if not app.can_edit_promo(v_fid) then raise exception 'not allowed'; end if;
  if p_placement not in ('promo', 'hero') then raise exception 'unknown placement'; end if;
  update home_promos set placement = p_placement, updated_by = auth.uid() where id = p_promo;
end $$;
revoke all on function public.set_promo_placement(uuid, text) from public, anon;
grant execute on function public.set_promo_placement(uuid, text) to authenticated;

-- The picture paths can change only through set_promo_picture, so the path check cannot be skipped.
create function app.guard_promo_picture() returns trigger language plpgsql as $$
begin
  if (new.picture_en_path is distinct from (case when tg_op = 'UPDATE' then old.picture_en_path end) or new.picture_th_path is distinct from (case when tg_op = 'UPDATE' then old.picture_th_path end))
     and coalesce(current_setting('app.allow_promo_picture', true), '') <> 'on' then
    raise exception 'use set_promo_picture to change a promo picture';
  end if;
  return new;
end $$;
create trigger home_promos_guard_picture before insert or update on home_promos for each row execute function app.guard_promo_picture();
