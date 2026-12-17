-- A picture for each service (Grab shows a photo on every item). The file lives in the vendor's own folder of the public vendor-photos bucket.
alter table offers add column photo_path text;

create function public.set_offer_photo(p_offer uuid, p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only vendors can set a service photo'; end if;
  if p_path is not null and p_path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  perform set_config('app.allow_offer_photo', 'on', true);
  update offers set photo_path = p_path where id = p_offer and vendor_id = auth.uid();
  if not found then raise exception 'service not found'; end if;
end $$;
revoke all on function public.set_offer_photo(uuid, text) from public, anon;
grant execute on function public.set_offer_photo(uuid, text) to authenticated;

-- The photo path can only change through set_offer_photo, so the folder check above cannot be skipped by writing the column directly.
create function app.guard_offer_photo() returns trigger language plpgsql as $$
begin
  if new.photo_path is distinct from (case when tg_op = 'UPDATE' then old.photo_path else null end) and coalesce(current_setting('app.allow_offer_photo', true), '') <> 'on' then
    raise exception 'use set_offer_photo to change a service photo';
  end if;
  return new;
end $$;
create trigger offers_guard_photo before insert or update on offers for each row execute function app.guard_offer_photo();
