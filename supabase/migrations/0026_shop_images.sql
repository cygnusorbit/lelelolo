-- Phase 21A: shop logo and banner.
-- Both live in the existing public vendor-photos bucket, inside the provider's own folder (the bucket's policies already enforce that).
-- A provider cannot write the columns directly (no column grant); set_vendor_image checks the path, like set_vendor_photo (0005).
alter table vendors add column logo_path text, add column banner_path text;
grant select (logo_path, banner_path) on vendors to anon, authenticated;

create function public.set_vendor_image(p_kind text, p_path text) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null or not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only vendors can set a shop image'; end if;
  if p_kind not in ('logo', 'banner') then raise exception 'image kind is not allowed'; end if;
  if p_path is not null and p_path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$') then raise exception 'invalid photo path'; end if;
  if p_kind = 'logo' then update vendors set logo_path = p_path where id = auth.uid();
  else update vendors set banner_path = p_path where id = auth.uid();
  end if;
end $$;
revoke all on function public.set_vendor_image(text, text) from public, anon;
grant execute on function public.set_vendor_image(text, text) to authenticated;

-- The public shop page also carries the two images.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', v.description, 'address', v.address, 'comes_to_you', v.comes_to_you,
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
