-- Phase 27B: text size, weight and font family, set from the website (Appearance).
-- Same rules as colours (migration 0019): the Master sets the platform values; a white-label franchise may set its own; everyone else uses the platform values.
-- Stored apart from the colours so a franchise can change its colours and keep the platform text settings, or the other way round.
-- The same limits live in packages/tokens (TEXT_SCALE_MIN/MAX, FONT_WEIGHT_STYLES, FONT_FAMILIES); packages/db-tests checks they agree.

create table app_typography (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid unique references franchises(id) on delete cascade,  -- null = the platform setting
  text_scale_pct integer not null default 100 check (text_scale_pct between 85 and 130),
  font_weight text not null default 'standard' check (font_weight in ('light', 'standard', 'bold')),
  font_family text not null default 'system' check (font_family in ('system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter')),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null
);
create unique index app_typography_one_platform on app_typography ((franchise_id is null)) where franchise_id is null;
alter table app_typography enable row level security;
-- Public like the colours (every screen uses them). Writes go only through the functions below.
create policy app_typography_read on app_typography for select to anon, authenticated using (true);
grant select on app_typography to anon, authenticated;
revoke insert, update, delete on app_typography from anon, authenticated;

insert into app_typography (franchise_id) values (null);

-- The text settings for a franchise (default: the caller's). A white-label franchise with its own row gets it; everyone else gets the platform row.
create function public.get_typography(p_franchise uuid default null)
returns table (text_scale_pct integer, font_weight text, font_family text, scope_franchise uuid)
language sql stable security definer set search_path = public as $$
  select a.text_scale_pct, a.font_weight, a.font_family, a.franchise_id
  from app_typography a
  cross join (select coalesce(p_franchise, app.my_franchise()) as id) f
  where a.franchise_id is null or (a.franchise_id = f.id and app.white_label(f.id))
  order by a.franchise_id is null
  limit 1
$$;

create function public.set_typography(p_franchise uuid, p_scale integer, p_weight text, p_family text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.can_style(p_franchise) then raise exception '%', app.style_refusal(p_franchise); end if;
  if p_scale is null or p_scale < 85 or p_scale > 130 then raise exception 'text size must be between 85 and 130 percent'; end if;
  if p_weight is null or p_weight not in ('light', 'standard', 'bold') then raise exception 'text weight must be light, standard or bold'; end if;
  if p_family is null or p_family not in ('system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter') then raise exception 'unknown font'; end if;
  if p_franchise is null then
    update app_typography set text_scale_pct = p_scale, font_weight = p_weight, font_family = p_family, updated_at = now(), updated_by = auth.uid()
    where franchise_id is null;
    if not found then
      insert into app_typography (franchise_id, text_scale_pct, font_weight, font_family, updated_by) values (null, p_scale, p_weight, p_family, auth.uid());
    end if;
  else
    insert into app_typography (franchise_id, text_scale_pct, font_weight, font_family, updated_by) values (p_franchise, p_scale, p_weight, p_family, auth.uid())
    on conflict (franchise_id) do update set text_scale_pct = excluded.text_scale_pct, font_weight = excluded.font_weight, font_family = excluded.font_family,
      updated_at = now(), updated_by = excluded.updated_by;
  end if;
end $$;

-- Platform: back to the standard text (100%, standard weight, the phone's font). Franchise: remove its own settings (it then uses the platform ones).
create function public.reset_typography(p_franchise uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (app.can_style(p_franchise) or (p_franchise is not null and app.is_master())) then raise exception '%', app.style_refusal(p_franchise); end if;
  if p_franchise is null then
    update app_typography set text_scale_pct = 100, font_weight = 'standard', font_family = 'system', updated_at = now(), updated_by = auth.uid() where franchise_id is null;
  else
    delete from app_typography where franchise_id = p_franchise;
  end if;
end $$;

revoke all on function public.get_typography(uuid) from public;
revoke all on function public.set_typography(uuid, integer, text, text) from public, anon;
revoke all on function public.reset_typography(uuid) from public, anon;
grant execute on function public.get_typography(uuid) to anon, authenticated;
grant execute on function public.set_typography(uuid, integer, text, text) to authenticated;
grant execute on function public.reset_typography(uuid) to authenticated;
