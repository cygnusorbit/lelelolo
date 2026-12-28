-- Migration 0078: a sixth text font for the Master to choose in Appearance > Text: Outfit (open licence, English letters; Thai text uses the phone's Thai font).
-- The font list lives in one check on app_typography and one check inside set_typography; both get the new key. Grants on set_typography are kept by create or replace.
alter table app_typography drop constraint app_typography_font_family_check;
alter table app_typography add constraint app_typography_font_family_check
  check (font_family in ('system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter', 'outfit'));

create or replace function public.set_typography(p_franchise uuid, p_scale integer, p_weight text, p_family text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.can_style(p_franchise) then raise exception '%', app.style_refusal(p_franchise); end if;
  if p_scale is null or p_scale < 85 or p_scale > 130 then raise exception 'text size must be between 85 and 130 percent'; end if;
  if p_weight is null or p_weight not in ('light', 'standard', 'bold') then raise exception 'text weight must be light, standard or bold'; end if;
  if p_family is null or p_family not in ('system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter', 'outfit') then raise exception 'unknown font'; end if;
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
