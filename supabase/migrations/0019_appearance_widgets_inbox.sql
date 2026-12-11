-- Phase 14: colours an admin can change, the home-screen widget list, and the messages inbox.
--
-- Colours: one platform row (franchise_id null) and one row per white-label franchise. Apps read them with get_appearance();
-- the Master (platform or any white-label franchise) and white-label franchise staff (their own) change them with set_appearance()
-- and reset_appearance(). The table itself checks the same contrast rules as packages/tokens (CONTRAST_RULES), so no write path
-- can store colours that make text unreadable.
-- Widgets: the same scopes. get_home_widgets() returns every widget the app knows, in order, with on/off.
-- Inbox: my_inbox() lists the caller's chats with the other person's shop name (or first name only), the last message and unread count.

-- ===== Colour maths (same formulas as packages/tokens: WCAG 2.1 relative luminance) =====
create function app.is_hex_color(v text) returns boolean
language sql immutable set search_path = public as $$ select coalesce(v ~ '^#[0-9A-F]{6}$', false) $$;

create function app.srgb_channel(pair text) returns double precision
language sql immutable set search_path = public as $$
  select (case when c <= 0.03928 then c / 12.92 else power((c + 0.055) / 1.055, 2.4) end)::double precision
  from (select ((('x' || pair)::bit(8))::int / 255.0)::double precision as c) s
$$;

create function app.hex_luminance(hex text) returns double precision
language sql immutable set search_path = public as $$
  select 0.2126 * app.srgb_channel(substr(hex, 2, 2)) + 0.7152 * app.srgb_channel(substr(hex, 4, 2)) + 0.0722 * app.srgb_channel(substr(hex, 6, 2))
$$;

create function app.contrast_ratio(a text, b text) returns double precision
language sql immutable set search_path = public as $$
  select (greatest(la, lb) + 0.05) / (least(la, lb) + 0.05)
  from (select app.hex_luminance(a) as la, app.hex_luminance(b) as lb) s
$$;

-- The first contrast rule a palette breaks, or null. Keep in step with CONTRAST_RULES in packages/tokens/src/index.ts.
create function app.palette_problem(p_primary text, p_primary_text text, p_background text, p_surface text, p_text text, p_text_muted text) returns text
language sql immutable set search_path = public as $$
  select case
    when app.contrast_ratio(p_text, p_background) + 1e-9 < 4.5 then 'text on background'
    when app.contrast_ratio(p_text, p_surface) + 1e-9 < 4.5 then 'text on surface'
    when app.contrast_ratio(p_text_muted, p_background) + 1e-9 < 4.5 then 'muted text on background'
    when app.contrast_ratio(p_text_muted, p_surface) + 1e-9 < 4.5 then 'muted text on surface'
    when app.contrast_ratio(p_primary_text, p_primary) + 1e-9 < 3 then 'button text on primary'
    when app.contrast_ratio(p_primary, p_background) + 1e-9 < 3 then 'primary on background'
  end
$$;

-- Platform default. Same values as defaultPalette in packages/tokens.
create function app.default_appearance(out primary_color text, out primary_text text, out background text, out surface text, out border text, out text_color text, out text_muted text)
language sql immutable set search_path = public as $$ select '#1494B8', '#FFFFFF', '#FFFFFF', '#F4F6F7', '#E1E6EA', '#1C2329', '#5C6873' $$;

create function app.white_label(p_franchise uuid) returns boolean
language sql stable security definer set search_path = public as
$$ select coalesce((select plan = 'white_label' from franchises where id = p_franchise), false) $$;

-- Who may change colours and widgets for a scope: the Master for the platform (null); the Master or the franchise's own staff for a white-label franchise.
create function app.can_style(p_franchise uuid) returns boolean
language sql stable security definer set search_path = public as $$
  select case when p_franchise is null then app.is_master()
              else (app.is_master() or app.is_staff_of(p_franchise)) and app.white_label(p_franchise) end
$$;

create function app.style_refusal(p_franchise uuid) returns text
language sql stable security definer set search_path = public as $$
  select case when p_franchise is not null and (app.is_master() or app.is_staff_of(p_franchise)) and not app.white_label(p_franchise)
              then 'only white-label franchises have their own colours and widgets' else 'not allowed' end
$$;

-- ===== Colours =====
create table app_appearance (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid unique references franchises(id) on delete cascade,  -- null = the platform default
  primary_color text not null,
  primary_text text not null,
  background text not null,
  surface text not null,
  border text not null,
  text_color text not null,
  text_muted text not null,
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  constraint app_appearance_readable check (
    case when app.is_hex_color(primary_color) and app.is_hex_color(primary_text) and app.is_hex_color(background) and app.is_hex_color(surface)
              and app.is_hex_color(border) and app.is_hex_color(text_color) and app.is_hex_color(text_muted)
         then app.palette_problem(primary_color, primary_text, background, surface, text_color, text_muted) is null
         else false end
  )
);
create unique index app_appearance_one_platform on app_appearance ((franchise_id is null)) where franchise_id is null;
alter table app_appearance enable row level security;
-- Colours are public (they are on every screen). Writes go only through the functions below.
create policy app_appearance_read on app_appearance for select to anon, authenticated using (true);
grant select on app_appearance to anon, authenticated;
revoke insert, update, delete on app_appearance from anon, authenticated;

insert into app_appearance (franchise_id, primary_color, primary_text, background, surface, border, text_color, text_muted)
  select null::uuid, d.primary_color, d.primary_text, d.background, d.surface, d.border, d.text_color, d.text_muted from app.default_appearance() d;

-- The colours for a franchise (default: the caller's). A white-label franchise with its own row gets it; everyone else gets the platform row.
create function public.get_appearance(p_franchise uuid default null)
returns table (primary_color text, primary_text text, background text, surface text, border text, text_color text, text_muted text, scope_franchise uuid)
language sql stable security definer set search_path = public as $$
  select a.primary_color, a.primary_text, a.background, a.surface, a.border, a.text_color, a.text_muted, a.franchise_id
  from app_appearance a
  cross join (select coalesce(p_franchise, app.my_franchise()) as id) f
  where a.franchise_id is null or (a.franchise_id = f.id and app.white_label(f.id))
  order by a.franchise_id is null
  limit 1
$$;

create function public.set_appearance(p_franchise uuid, p_primary text, p_primary_text text, p_background text, p_surface text, p_border text, p_text text, p_text_muted text) returns void
language plpgsql security definer set search_path = public as $$
declare
  c text[] := array[upper(trim(p_primary)), upper(trim(p_primary_text)), upper(trim(p_background)), upper(trim(p_surface)), upper(trim(p_border)), upper(trim(p_text)), upper(trim(p_text_muted))];
  problem text;
begin
  if not app.can_style(p_franchise) then raise exception '%', app.style_refusal(p_franchise); end if;
  if exists (select 1 from unnest(c) v where not app.is_hex_color(v)) then raise exception 'every colour must be a hex value like #1494B8'; end if;
  problem := app.palette_problem(c[1], c[2], c[3], c[4], c[6], c[7]);
  if problem is not null then raise exception 'colours too close together: %', problem; end if;
  if p_franchise is null then
    update app_appearance set primary_color = c[1], primary_text = c[2], background = c[3], surface = c[4], border = c[5], text_color = c[6], text_muted = c[7],
      updated_at = now(), updated_by = auth.uid()
    where franchise_id is null;
    if not found then
      insert into app_appearance (franchise_id, primary_color, primary_text, background, surface, border, text_color, text_muted, updated_by)
      values (null, c[1], c[2], c[3], c[4], c[5], c[6], c[7], auth.uid());
    end if;
  else
    insert into app_appearance (franchise_id, primary_color, primary_text, background, surface, border, text_color, text_muted, updated_by)
    values (p_franchise, c[1], c[2], c[3], c[4], c[5], c[6], c[7], auth.uid())
    on conflict (franchise_id) do update set primary_color = excluded.primary_color, primary_text = excluded.primary_text, background = excluded.background,
      surface = excluded.surface, border = excluded.border, text_color = excluded.text_color, text_muted = excluded.text_muted, updated_at = now(), updated_by = excluded.updated_by;
  end if;
end $$;

-- Platform: back to the default colours. Franchise: remove its own colours (it then uses the platform colours).
create function public.reset_appearance(p_franchise uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (app.can_style(p_franchise) or (p_franchise is not null and app.is_master())) then raise exception '%', app.style_refusal(p_franchise); end if;
  if p_franchise is null then
    update app_appearance a set primary_color = d.primary_color, primary_text = d.primary_text, background = d.background, surface = d.surface, border = d.border,
      text_color = d.text_color, text_muted = d.text_muted, updated_at = now(), updated_by = auth.uid()
    from app.default_appearance() d where a.franchise_id is null;
  else
    delete from app_appearance where franchise_id = p_franchise;
  end if;
end $$;

-- ===== Home-screen widgets =====
-- Every widget an app knows, in default order. Keep in step with CUSTOMER_WIDGETS and VENDOR_WIDGETS in packages/types/src/appearance.ts.
create function app.default_home_widgets(p_app text) returns table (widget_key text, sort_order integer)
language sql immutable set search_path = public as $$
  select t.k, (t.o * 10)::integer
  from unnest(case p_app
    when 'customer' then array['services', 'request_now', 'promo_invite', 'nearby', 'map_preview', 'coins', 'recent_orders']
    when 'vendor' then array['today', 'new_requests', 'upcoming_orders', 'rating', 'coins']
    else array[]::text[] end) with ordinality as t(k, o)
$$;

create function app.is_known_widget(p_app text, p_key text) returns boolean
language sql immutable set search_path = public as
$$ select exists (select 1 from app.default_home_widgets(p_app) d where d.widget_key = p_key) $$;

create table home_widgets (
  id uuid primary key default gen_random_uuid(),
  app text not null check (app in ('customer', 'vendor')),
  widget_key text not null,
  franchise_id uuid references franchises(id) on delete cascade,  -- null = the platform list
  enabled boolean not null default true,
  sort_order integer not null check (sort_order between 0 and 10000),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  constraint home_widgets_known check (app.is_known_widget(app, widget_key))
);
create unique index home_widgets_platform_key on home_widgets (app, widget_key) where franchise_id is null;
create unique index home_widgets_franchise_key on home_widgets (app, widget_key, franchise_id) where franchise_id is not null;
alter table home_widgets enable row level security;
create policy home_widgets_read on home_widgets for select to anon, authenticated using (true);
grant select on home_widgets to anon, authenticated;
revoke insert, update, delete on home_widgets from anon, authenticated;

insert into home_widgets (app, widget_key, franchise_id, enabled, sort_order)
  select a.app, d.widget_key, null::uuid, true, d.sort_order from (values ('customer'), ('vendor')) a(app) cross join lateral app.default_home_widgets(a.app) d;

-- Every widget the app knows, in order, with on/off. A white-label franchise's own list wins over the platform list;
-- a widget added by a later migration shows up switched on until an admin changes it.
create function public.get_home_widgets(p_app text, p_franchise uuid default null)
returns table (widget_key text, enabled boolean, sort_order integer, from_franchise boolean)
language sql stable security definer set search_path = public as $$
  with f as (select coalesce(p_franchise, app.my_franchise()) as id),
  own as (select w.widget_key, w.enabled, w.sort_order from home_widgets w join f on w.franchise_id = f.id where w.app = p_app and app.white_label(f.id)),
  base as (select w.widget_key, w.enabled, w.sort_order from home_widgets w where w.app = p_app and w.franchise_id is null)
  select d.widget_key,
         coalesce(o.enabled, b.enabled, true),
         coalesce(o.sort_order, b.sort_order, d.sort_order),
         o.widget_key is not null
  from app.default_home_widgets(p_app) d
  left join own o on o.widget_key = d.widget_key
  left join base b on b.widget_key = d.widget_key
  order by 3, 1
$$;

-- Saves the whole list at once: p_keys in the order to show, p_enabled the switch for each. Every known widget must be listed once.
create function public.set_home_widgets(p_app text, p_franchise uuid, p_keys text[], p_enabled boolean[]) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.can_style(p_franchise) then raise exception '%', app.style_refusal(p_franchise); end if;
  if p_app is null or p_app not in ('customer', 'vendor') then raise exception 'unknown app'; end if;
  if p_keys is null or p_enabled is null or cardinality(p_keys) <> cardinality(p_enabled) then raise exception 'each widget needs one switch'; end if;
  if exists (select 1 from unnest(p_keys) k where not app.is_known_widget(p_app, k)) then raise exception 'unknown widget'; end if;
  if (select count(distinct k) from unnest(p_keys) k) <> cardinality(p_keys) then raise exception 'a widget is listed twice'; end if;
  if (select count(*) from app.default_home_widgets(p_app)) <> cardinality(p_keys) then raise exception 'list every widget once'; end if;
  if exists (select 1 from unnest(p_enabled) e where e is null) then raise exception 'each widget needs one switch'; end if;
  delete from home_widgets w where w.app = p_app and w.franchise_id is not distinct from p_franchise;
  insert into home_widgets (app, widget_key, franchise_id, enabled, sort_order, updated_by)
    select p_app, t.k, p_franchise, t.e, (t.i * 10)::integer, auth.uid() from unnest(p_keys, p_enabled) with ordinality as t(k, e, i);
end $$;

-- Platform: back to the default list (all on). Franchise: remove its own list (it then uses the platform list).
create function public.reset_home_widgets(p_app text, p_franchise uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (app.can_style(p_franchise) or (p_franchise is not null and app.is_master())) then raise exception '%', app.style_refusal(p_franchise); end if;
  if p_app is null or p_app not in ('customer', 'vendor') then raise exception 'unknown app'; end if;
  delete from home_widgets w where w.app = p_app and w.franchise_id is not distinct from p_franchise;
  if p_franchise is null then
    insert into home_widgets (app, widget_key, franchise_id, enabled, sort_order, updated_by)
      select p_app, d.widget_key, null, true, d.sort_order, auth.uid() from app.default_home_widgets(p_app) d;
  end if;
end $$;

-- ===== Messages inbox =====
-- One row per chat the caller is in, newest first. The other person is shown by shop name, or by first name only (never a phone number).
create function public.my_inbox()
returns table (conversation_id uuid, order_id uuid, other_name text, last_body text, last_has_image boolean, last_at timestamptz, unread integer)
language sql stable security definer set search_path = public as $$
  select c.id, c.order_id,
         coalesce(v.shop_name, nullif(split_part(trim(coalesce(p.display_name, '')), ' ', 1), '')),
         lm.body, coalesce(lm.image_path is not null, false), lm.created_at,
         (select count(*)::integer from messages m2
           where m2.conversation_id = c.id and m2.sender_id <> me.user_id and (me.last_read_at is null or m2.created_at > me.last_read_at))
  from conversation_members me
  join conversations c on c.id = me.conversation_id
  left join lateral (select cm.user_id from conversation_members cm where cm.conversation_id = c.id and cm.user_id <> me.user_id limit 1) other on true
  left join vendors v on v.id = other.user_id
  left join profiles p on p.id = other.user_id
  left join lateral (select m.body, m.image_path, m.created_at from messages m where m.conversation_id = c.id order by m.created_at desc limit 1) lm on true
  where me.user_id = auth.uid()
  order by lm.created_at desc nulls last
  limit 100
$$;

-- ===== Access =====
revoke all on function public.get_appearance(uuid) from public;
revoke all on function public.set_appearance(uuid, text, text, text, text, text, text, text) from public, anon;
revoke all on function public.reset_appearance(uuid) from public, anon;
revoke all on function public.get_home_widgets(text, uuid) from public;
revoke all on function public.set_home_widgets(text, uuid, text[], boolean[]) from public, anon;
revoke all on function public.reset_home_widgets(text, uuid) from public, anon;
revoke all on function public.my_inbox() from public, anon;
grant execute on function public.get_appearance(uuid) to anon, authenticated;
grant execute on function public.get_home_widgets(text, uuid) to anon, authenticated;
grant execute on function public.set_appearance(uuid, text, text, text, text, text, text, text) to authenticated;
grant execute on function public.reset_appearance(uuid) to authenticated;
grant execute on function public.set_home_widgets(text, uuid, text[], boolean[]) to authenticated;
grant execute on function public.reset_home_widgets(text, uuid) to authenticated;
grant execute on function public.my_inbox() to authenticated;
