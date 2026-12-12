-- Phase 22B: the Pro switch, search boost and shop theme colours.
-- Everyone is Pro while "everyone_pro" is on (the beta). The Master turns it off when paid plans start; after that a provider is Pro only until
-- the date set by the Master or the franchise (pro_until). When Pro ends, Pro tools switch off; the shop, reviews and order history stay.

create table pro_settings (
  id boolean primary key default true check (id),
  everyone_pro boolean not null default true,
  boost_percent integer not null default 0 check (boost_percent between 0 and 50),
  palette text[] not null default array['#1494b8', '#e11d48', '#16a34a', '#f59e0b', '#7c3aed', '#0f172a']
);
insert into pro_settings default values;
alter table pro_settings enable row level security;
revoke all on pro_settings from anon, authenticated;
grant select on pro_settings to authenticated;
create policy pro_settings_master_read on pro_settings for select to authenticated using (app.is_master());

-- Not readable by anyone directly (columns are granted one by one and these are left out); the functions below are the way in.
alter table vendors add column pro_until timestamptz, add column theme_color text check (theme_color is null or theme_color ~ '^#[0-9A-Fa-f]{6}$');

create function app.is_pro(p_vendor uuid) returns boolean language sql stable security definer set search_path = public as $$
  select coalesce((select everyone_pro from pro_settings), true) or coalesce((select v.pro_until > now() from vendors v where v.id = p_vendor), false)
$$;
revoke all on function app.is_pro(uuid) from public, anon, authenticated;

create function public.set_pro_settings(p_everyone boolean, p_boost integer, p_palette text[]) returns void language plpgsql security definer set search_path = public as $$
declare c text; colours text[] := '{}';
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if p_everyone is null then raise exception 'choose whether everyone is Pro'; end if;
  if p_boost is null or p_boost not between 0 and 50 then raise exception 'boost must be 0 to 50 percent'; end if;
  foreach c in array coalesce(p_palette, '{}') loop
    c := lower(btrim(c));
    if c !~ '^#[0-9a-f]{6}$' then raise exception 'colours look like #1494b8'; end if;
    if not (c = any(colours)) then colours := colours || c; end if;
  end loop;
  if coalesce(array_length(colours, 1), 0) not between 1 and 12 then raise exception 'give 1 to 12 colours'; end if;
  update pro_settings set everyone_pro = p_everyone, boost_percent = p_boost, palette = colours;
end $$;
revoke all on function public.set_pro_settings(boolean, integer, text[]) from public, anon;
grant execute on function public.set_pro_settings(boolean, integer, text[]) to authenticated;

-- Master, or staff of the provider's franchise. A date within 3 years from now, or null to end Pro now.
create function public.grant_pro(p_vendor uuid, p_until timestamptz) returns void language plpgsql security definer set search_path = public as $$
declare v vendors;
begin
  select * into v from vendors where id = p_vendor;
  if v.id is null then raise exception 'provider not found'; end if;
  if not (app.is_master() or app.is_staff_of(v.franchise_id)) then raise exception 'not allowed'; end if;
  if p_until is not null and (p_until <= now() or p_until > now() + interval '3 years') then raise exception 'Pro end date must be in the future, within 3 years'; end if;
  update vendors set pro_until = p_until where id = v.id;
  if p_until is not null then
    perform app.queue_push(v.id, 'You now have Pro', 'Pro tools are open to you until ' || to_char(p_until at time zone 'UTC', 'YYYY-MM-DD') || '.',
      'คุณได้รับ Pro แล้ว', 'เครื่องมือ Pro เปิดให้ใช้จนถึง ' || to_char(p_until at time zone 'UTC', 'YYYY-MM-DD'), jsonb_build_object('kind', 'alerts'));
  end if;
end $$;
revoke all on function public.grant_pro(uuid, timestamptz) from public, anon;
grant execute on function public.grant_pro(uuid, timestamptz) to authenticated;

-- Providers the caller may manage, with their Pro state (500 at most). Staff see their own franchise only.
create function public.pro_roster() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', v.id, 'shop_name', v.shop_name, 'pro_until', v.pro_until, 'pro', app.is_pro(v.id)) order by v.shop_name), '[]'::jsonb)
  from (select * from vendors v0 where v0.approved and (app.is_master() or app.is_staff_of(v0.franchise_id)) order by v0.shop_name limit 500) v
$$;
revoke all on function public.pro_roster() from public, anon;
grant execute on function public.pro_roster() to authenticated;

-- What the provider sees about their own plan.
create function public.my_pro() returns jsonb language plpgsql stable security definer set search_path = public as $$
declare v vendors; s pro_settings;
begin
  select * into v from vendors where id = auth.uid();
  if v.id is null then raise exception 'only providers have a plan'; end if;
  select * into s from pro_settings;
  return jsonb_build_object('pro', app.is_pro(v.id), 'everyone_pro', s.everyone_pro, 'pro_until', v.pro_until, 'theme_color', v.theme_color, 'palette', to_jsonb(s.palette));
end $$;
revoke all on function public.my_pro() from public, anon;
grant execute on function public.my_pro() to authenticated;

-- A colour for the shop screen and page: Pro only, from the Master's palette. null always clears it.
create function public.set_shop_theme(p_color text) returns void language plpgsql security definer set search_path = public as $$
declare c text := lower(btrim(coalesce(p_color, '')));
begin
  if not exists (select 1 from vendors where id = auth.uid()) then raise exception 'only providers can set a shop colour'; end if;
  if c = '' then update vendors set theme_color = null where id = auth.uid(); return; end if;
  if not app.is_pro(auth.uid()) then raise exception 'this is a Pro feature'; end if;
  if not (c = any(select lower(x) from pro_settings, unnest(palette) x)) then raise exception 'that colour is not allowed'; end if;
  update vendors set theme_color = c where id = auth.uid();
end $$;
revoke all on function public.set_shop_theme(text) from public, anon;
grant execute on function public.set_shop_theme(text) to authenticated;

-- The colour customers see: only while the provider is Pro, the shop is public, and the colour is still in the palette.
create function public.shop_theme(p_vendor uuid) returns text language sql stable security definer set search_path = public as $$
  select v.theme_color from vendors v, pro_settings s
  where v.id = p_vendor and v.approved and v.published and app.is_pro(v.id) and lower(v.theme_color) = any(select lower(x) from unnest(s.palette) x)
$$;
revoke all on function public.shop_theme(uuid) from public;
grant execute on function public.shop_theme(uuid) to anon, authenticated;

-- Who ranks a little higher in search. While everyone is Pro nobody is singled out, so the list is empty.
create function public.search_boost() returns jsonb language sql stable security definer set search_path = public as $$
  select jsonb_build_object('percent', s.boost_percent,
    'vendor_ids', case when s.everyone_pro or s.boost_percent = 0 then '[]'::jsonb
                       else coalesce((select jsonb_agg(v.id) from vendors v where v.approved and v.published and v.pro_until > now()), '[]'::jsonb) end)
  from pro_settings s
$$;
revoke all on function public.search_boost() from public;
grant execute on function public.search_boost() to anon, authenticated;

-- The public shop page also carries the colour.
create or replace function public.public_shop(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; r jsonb; hide boolean;
begin
  select * into v from vendors where id = p_vendor and approved and published;
  if v.id is null then return null; end if;
  select coalesce(c.privacy_level = 'private', false) into hide from categories c where c.id = v.category_id;
  select jsonb_build_object(
    'id', v.id, 'shop_name', v.shop_name, 'description', case when hide then null else v.description end, 'address', case when hide then null else v.address end,
    'comes_to_you', v.comes_to_you, 'verified', v.verified, 'theme_color', public.shop_theme(v.id),
    'online', v.online, 'schedule', v.schedule, 'profile_photo_path', v.profile_photo_path, 'logo_path', v.logo_path, 'banner_path', v.banner_path,
    'rating', (select jsonb_build_object('average', s.rating_average, 'count', s.review_count) from vendor_rating_stats s where s.vendor_id = v.id),
    'sections', coalesce((select jsonb_agg(jsonb_build_object('id', s.id, 'title', s.title) order by s.sort, s.created_at) from shop_sections s where s.vendor_id = v.id), '[]'::jsonb),
    'offers', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'title', o.title, 'price_minor', o.price_minor, 'section_id', o.section_id,
                'sold_out', (not o.available) or (o.stock is not null and o.stock = 0)) order by o.title) from offers o where o.vendor_id = v.id and o.active), '[]'::jsonb)
  ) into r;
  return r;
end $$;
