-- Appearance, beyond colours and text: corners, shadow, card lines, button height, spacing, three extra colours, icon style, which buttons Home shows,
-- and two pictures (a Vendor without a photo, the Notification prompt). Named by the user 2026-12-31 (Boxes, Pictures and icons, Buttons on Home).
-- Same scopes as the colours (0019, 0067): the platform (Master), a Country (Master), a white-label franchise (its own staff). A person gets their
-- white-label franchise's look, else their Country's, else the platform's. The same limits live in packages/tokens (LOOK_LIMITS); packages/db-tests checks they agree.
create table app_look (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid unique references franchises(id) on delete cascade,
  country_id uuid unique references countries(id) on delete cascade,
  header_color text check (header_color is null or app.is_hex_color(header_color)),        -- null = the brand colour
  offer_color text not null default '#C2410C' check (app.is_hex_color(offer_color)),
  line_icon_color text check (line_icon_color is null or app.is_hex_color(line_icon_color)), -- null = the brand colour
  corner_control integer not null default 4 check (corner_control between 0 and 28),
  corner_card integer not null default 4 check (corner_card between 0 and 28),
  shadow text not null default 'soft' check (shadow in ('none', 'soft', 'strong')),
  card_lines boolean not null default true,
  button_height integer not null default 52 check (button_height between 44 and 60),
  space text not null default 'normal' check (space in ('compact', 'normal', 'roomy')),
  show_scan boolean not null default true,
  show_rewards boolean not null default true,
  show_account boolean not null default true,
  show_floating boolean not null default true,
  service_icons text not null default 'coloured' check (service_icons in ('coloured', 'line')),
  tab_icons text not null default 'line' check (tab_icons in ('line', 'filled')),
  service_icon_size integer not null default 48 check (service_icon_size between 28 and 48),
  no_photo_path text,
  bell_path text,
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  constraint app_look_one_scope check (franchise_id is null or country_id is null)
);
create unique index app_look_one_platform on app_look ((true)) where franchise_id is null and country_id is null;
alter table app_look enable row level security;
create policy app_look_read on app_look for select to anon, authenticated using (true);
grant select on app_look to anon, authenticated;
revoke insert, update, delete on app_look from anon, authenticated;
insert into app_look default values;

-- Who may change a look: the Master for the platform and a Country; for a franchise the same rule as its colours.
create function app.can_set_look(p_franchise uuid, p_country uuid) returns boolean language sql stable security definer set search_path = public as
$$ select case when p_country is not null then p_franchise is null and app.is_master() else app.can_style(p_franchise) end $$;

-- The folder a look's pictures live in: the franchise's or Country's id, or "platform".
create function app.look_folder(p_franchise uuid, p_country uuid) returns text language sql immutable set search_path = public as $$ select coalesce(p_franchise::text, p_country::text, 'platform') $$;

create function public.get_app_look(p_franchise uuid default null, p_country uuid default null) returns setof app_look
language sql stable security definer set search_path = public as $$
  select l.* from app_look l
  cross join (select coalesce(p_franchise, case when p_country is null then app.my_franchise() end) as fid) x
  left join franchises f on f.id = x.fid
  where (l.franchise_id = x.fid and app.white_label(x.fid)) or l.country_id = coalesce(p_country, f.country_id) or (l.franchise_id is null and l.country_id is null)
  order by l.franchise_id is null, l.country_id is null
  limit 1
$$;

-- Saves every setting of one look at once. A key that is missing or unknown is refused, so an old page can never wipe a newer setting.
create function public.set_app_look(p_franchise uuid, p_country uuid, p_look jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare
  keys constant text[] := array['header_color', 'offer_color', 'line_icon_color', 'corner_control', 'corner_card', 'shadow', 'card_lines', 'button_height', 'space', 'show_scan',
    'show_rewards', 'show_account', 'show_floating', 'service_icons', 'tab_icons', 'service_icon_size', 'no_photo_path', 'bell_path'];
  v app_look%rowtype;
  p text;
begin
  if not app.can_set_look(p_franchise, p_country) then
    raise exception '%', case when p_country is not null then 'only the master can set a country theme' else app.style_refusal(p_franchise) end;
  end if;
  if p_country is not null and not exists (select 1 from countries where id = p_country) then raise exception 'country not found'; end if;
  if p_look is null or jsonb_typeof(p_look) <> 'object' or not (p_look ?& keys) or exists (select 1 from jsonb_object_keys(p_look) k where k <> all (keys)) then
    raise exception 'the look must hold every setting and nothing else';
  end if;
  v := jsonb_populate_record(null::app_look, p_look);
  v.header_color := upper(v.header_color); v.offer_color := upper(v.offer_color); v.line_icon_color := upper(v.line_icon_color);
  foreach p in array array[v.no_photo_path, v.bell_path] loop
    if p is not null and p !~ ('^' || app.look_folder(p_franchise, p_country) || '/(nophoto|bell)-[0-9]{10,16}\.(png|jpg|webp)$') then raise exception 'invalid picture path'; end if;
  end loop;
  delete from app_look l where l.franchise_id is not distinct from p_franchise and l.country_id is not distinct from p_country;
  insert into app_look (franchise_id, country_id, header_color, offer_color, line_icon_color, corner_control, corner_card, shadow, card_lines, button_height, space, show_scan,
      show_rewards, show_account, show_floating, service_icons, tab_icons, service_icon_size, no_photo_path, bell_path, updated_by)
    values (p_franchise, p_country, v.header_color, v.offer_color, v.line_icon_color, v.corner_control, v.corner_card, v.shadow, v.card_lines, v.button_height, v.space, v.show_scan,
      v.show_rewards, v.show_account, v.show_floating, v.service_icons, v.tab_icons, v.service_icon_size, v.no_photo_path, v.bell_path, auth.uid());
end $$;

-- Platform: back to the standard look. A Country or franchise: remove its own (it then uses the platform's).
create function public.reset_app_look(p_franchise uuid, p_country uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (app.can_set_look(p_franchise, p_country) or (p_franchise is not null and p_country is null and app.is_master())) then raise exception '%', app.style_refusal(p_franchise); end if;
  delete from app_look l where l.franchise_id is not distinct from p_franchise and l.country_id is not distinct from p_country;
  if p_franchise is null and p_country is null then insert into app_look (updated_by) values (auth.uid()); end if;
end $$;

revoke all on function app.can_set_look(uuid, uuid) from public;
grant execute on function app.can_set_look(uuid, uuid) to authenticated;
revoke all on function public.get_app_look(uuid, uuid) from public;
grant execute on function public.get_app_look(uuid, uuid) to anon, authenticated;
revoke all on function public.set_app_look(uuid, uuid, jsonb) from public, anon;
grant execute on function public.set_app_look(uuid, uuid, jsonb) to authenticated;
revoke all on function public.reset_app_look(uuid, uuid) from public, anon;
grant execute on function public.reset_app_look(uuid, uuid) to authenticated;

-- Pictures of a look: public to read; written by the Master anywhere, by a white-label franchise's staff only in its own folder.
create function app.can_write_look_picture(p_name text) returns boolean language sql stable security definer set search_path = public as $$
  select app.is_master() or case when app.is_uuid_text(split_part(p_name, '/', 1)) then app.can_style(split_part(p_name, '/', 1)::uuid) else false end
$$;
grant execute on function app.can_write_look_picture(text) to authenticated;
do $$
begin
  if exists (select 1 from information_schema.schemata where schema_name = 'storage') then
    insert into storage.buckets (id, name, public) values ('look-pictures', 'look-pictures', true) on conflict (id) do nothing;
    execute $p$create policy look_pictures_read on storage.objects for select to anon, authenticated using (bucket_id = 'look-pictures')$p$;
    execute $p$create policy look_pictures_insert on storage.objects for insert to authenticated with check (bucket_id = 'look-pictures' and app.can_write_look_picture(name))$p$;
    execute $p$create policy look_pictures_update on storage.objects for update to authenticated using (bucket_id = 'look-pictures' and app.can_write_look_picture(name))$p$;
    execute $p$create policy look_pictures_delete on storage.objects for delete to authenticated using (bucket_id = 'look-pictures' and app.can_write_look_picture(name))$p$;
  end if;
end $$;

-- The standard colours of the redesign (deep teal). Same values as defaultPalette in packages/tokens. A platform that still has the old standard colours
-- gets the new ones; colours an admin chose are never touched.
create or replace function app.default_appearance(out primary_color text, out primary_text text, out background text, out surface text, out border text, out text_color text, out text_muted text)
language sql immutable set search_path = public as $$ select '#0B4F63', '#FFFFFF', '#FFFFFF', '#F4F7F8', '#D5DFE3', '#10262E', '#52676F' $$;
update app_appearance a set primary_color = d.primary_color, primary_text = d.primary_text, background = d.background, surface = d.surface, border = d.border, text_color = d.text_color, text_muted = d.text_muted
from app.default_appearance() d
where a.franchise_id is null and (a.primary_color, a.primary_text, a.background, a.surface, a.border, a.text_color, a.text_muted) = ('#1494B8', '#FFFFFF', '#FFFFFF', '#F4F6F7', '#E1E6EA', '#1C2329', '#5C6873');
