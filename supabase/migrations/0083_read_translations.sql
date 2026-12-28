-- Translations step 4: the apps read the Promos and Notices translations (English when a text is missing).
-- 1) Two read functions that only show texts of a language the Master has switched on.
-- 2) A phone can register any language the Master switched on, so a push notice reaches it in that language.

-- Promo texts for the cards a person can see (the same visibility as the promo itself).
create function public.my_promo_translations(p_ids uuid[], p_language text) returns table (entity_id uuid, field text, text_value text)
language sql stable security definer set search_path = public as $$
  select t.entity_id, t.field, t.text_value
  from translations t
  where t.entity = 'promo' and p_language <> 'en' and t.language_code = p_language
    and t.entity_id = any(coalesce(p_ids, '{}'::uuid[]))
    and app.can_read_translation('promo', t.entity_id)
    and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.my_promo_translations(uuid[], text) from public;
grant execute on function public.my_promo_translations(uuid[], text) to anon, authenticated;

-- Notice texts only for the notices that sit in the caller's own notification centre (a notice's translations are private to staff otherwise).
create function public.my_notice_translations(p_language text) returns table (entity_id uuid, field text, text_value text)
language sql stable security definer set search_path = public as $$
  select t.entity_id, t.field, t.text_value
  from translations t
  where auth.uid() is not null and t.entity = 'notice' and p_language <> 'en' and t.language_code = p_language
    and t.entity_id in (
      select case when n.data->>'noticeId' ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then (n.data->>'noticeId')::uuid end
      from notifications n where n.user_id = auth.uid())
    and exists (select 1 from languages l where l.code = t.language_code and l.active)
$$;
revoke all on function public.my_notice_translations(text) from public, anon;
grant execute on function public.my_notice_translations(text) to authenticated;

-- A phone's language is any language code; an unknown or switched-off language is saved as English.
alter table device_push_tokens drop constraint device_push_tokens_locale_check;
alter table device_push_tokens add constraint device_push_tokens_locale_check check (locale ~ '^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$');
create or replace function public.register_push_token(p_token text, p_platform text, p_app text, p_locale text default 'en') returns void
language plpgsql security definer set search_path = public as $$
declare v_locale text := case when exists (select 1 from languages l where l.code = p_locale and l.active) then p_locale else 'en' end;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_token is null or p_token !~ '^(Expo|Exponent)PushToken\[.+\]$' then raise exception 'not an Expo push token'; end if;
  insert into device_push_tokens (user_id, token, platform, app, locale)
  values (auth.uid(), p_token, p_platform, p_app, v_locale)
  on conflict (token) do update set user_id = auth.uid(), platform = excluded.platform, app = excluded.app, locale = excluded.locale, last_seen_at = now();
end $$;
