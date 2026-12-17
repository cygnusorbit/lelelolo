-- Phase 29C: website admin theme, saved per staff member (Master and franchise staff). Only changes how the website looks for that person.
-- The theme names are the same list as WEB_THEMES in packages/tokens (webThemes.ts); packages/db-tests checks they agree. Change both together.
-- No row = the person never chose: the website uses its default theme (DEFAULT_WEB_THEME in packages/tokens), so the default is not stored here.

create table staff_ui_prefs (
  user_id uuid primary key references profiles(id) on delete cascade,
  web_theme text not null check (web_theme in ('grab', 'sash')),
  updated_at timestamptz not null default now()
);
alter table staff_ui_prefs enable row level security;
-- Only the owner reads their row. Writes go only through the functions below.
create policy staff_ui_prefs_own_read on staff_ui_prefs for select to authenticated using (user_id = auth.uid());
-- Supabase grants everything on new tables to anon and authenticated by default: take it all back, then allow reading only.
revoke all on staff_ui_prefs from anon, authenticated;
grant select on staff_ui_prefs to authenticated;

-- The caller's saved theme, or null when they never chose one (or are not signed in).
create function public.get_web_theme() returns text
language sql stable security definer set search_path = public as $$
  select web_theme from staff_ui_prefs where user_id = auth.uid()
$$;

-- Save the caller's theme. Only Master and franchise staff use the website, so only they can save one.
create function public.set_web_theme(p_theme text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if coalesce(app.my_role()::text, '') not in ('master', 'franchise') then raise exception 'not allowed: only website staff choose a website theme'; end if;
  if p_theme is null or p_theme not in ('grab', 'sash') then raise exception 'unknown theme'; end if;
  insert into staff_ui_prefs (user_id, web_theme) values (auth.uid(), p_theme)
  on conflict (user_id) do update set web_theme = excluded.web_theme, updated_at = now();
end $$;

-- Forget the caller's choice: the website goes back to its default theme.
create function public.reset_web_theme() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from staff_ui_prefs where user_id = auth.uid();
end $$;

revoke all on function public.get_web_theme() from public, anon;
revoke all on function public.set_web_theme(text) from public, anon;
revoke all on function public.reset_web_theme() from public, anon;
grant execute on function public.get_web_theme() to authenticated;
grant execute on function public.set_web_theme(text) to authenticated;
grant execute on function public.reset_web_theme() to authenticated;
