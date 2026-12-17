-- Phase 29F: each staff member can also save their own colours for each website theme (every colour in WEB_COLOUR_KEYS, packages/tokens webThemes.ts).
-- Stored with the theme in staff_ui_prefs as {"sash": {"page": "#F0F0F5", ...}, "grab": {...}}; a colour that is missing keeps the theme's own value.
-- The colour names are the same list as WEB_COLOUR_KEYS; packages/db-tests checks they agree. Change both together.

alter table staff_ui_prefs add column web_colours jsonb not null default '{}'::jsonb
  check (jsonb_typeof(web_colours) = 'object' and pg_column_size(web_colours) < 4000);

-- True when the value is {theme: {colour: "#RRGGBB"}} with known themes and colour names only (capital hex, six digits).
create function app.valid_web_colours(p jsonb) returns boolean
language plpgsql immutable as $$
declare t text; tv jsonb; k text; kv jsonb;
begin
  if p is null or jsonb_typeof(p) <> 'object' then return false; end if;
  for t, tv in select key, value from jsonb_each(p) loop
    if t not in ('grab', 'sash') or jsonb_typeof(tv) <> 'object' then return false; end if;
    for k, kv in select key, value from jsonb_each(tv) loop
      if k not in ('page', 'card', 'line', 'text', 'muted', 'menu', 'menuText', 'topBar', 'success', 'danger', 'warning', 'info') then return false; end if;
      if jsonb_typeof(kv) <> 'string' or (kv #>> '{}') !~ '^#[0-9A-F]{6}$' then return false; end if;
    end loop;
  end loop;
  return true;
end $$;

-- The caller's saved look, or null when they never saved one (or are not signed in): {"theme": "sash", "colours": {...}}.
create function public.get_web_look() returns jsonb
language sql stable security definer set search_path = public as $$
  select jsonb_build_object('theme', web_theme, 'colours', web_colours) from staff_ui_prefs where user_id = auth.uid()
$$;

-- Save the caller's theme and colours together. Only Master and franchise staff use the website, so only they can save.
create function public.set_web_look(p_theme text, p_colours jsonb) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if coalesce(app.my_role()::text, '') not in ('master', 'franchise') then raise exception 'not allowed: only website staff choose a website theme'; end if;
  if p_theme is null or p_theme not in ('grab', 'sash') then raise exception 'unknown theme'; end if;
  if not app.valid_web_colours(coalesce(p_colours, '{}'::jsonb)) then raise exception 'unknown colour or bad colour value'; end if;
  insert into staff_ui_prefs (user_id, web_theme, web_colours) values (auth.uid(), p_theme, coalesce(p_colours, '{}'::jsonb))
  on conflict (user_id) do update set web_theme = excluded.web_theme, web_colours = excluded.web_colours, updated_at = now();
end $$;

revoke all on function app.valid_web_colours(jsonb) from public, anon;
revoke all on function public.get_web_look() from public, anon;
revoke all on function public.set_web_look(text, jsonb) from public, anon;
grant execute on function public.get_web_look() to authenticated;
grant execute on function public.set_web_look(text, jsonb) to authenticated;
