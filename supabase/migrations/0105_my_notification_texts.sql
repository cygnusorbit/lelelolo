-- Step 5e-3a: a person's own notifications that came from a message template, in the language they ask for.
-- A language that is off, or has no text, gives English. A notification without a template is not returned (the app shows its stored text).
create function public.my_notification_texts(p_language text) returns table (id uuid, title text, body text)
language plpgsql stable security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  return query
    select n.id, r.title, r.body
    from (select x.id, x.data from notifications x where x.user_id = auth.uid() and x.data ? 'messageKey' order by x.created_at desc limit 200) n
    cross join lateral app.render_message(n.data->>'messageKey', coalesce(nullif(left(btrim(coalesce(p_language, '')), 20), ''), 'en'), coalesce(n.data->'messageParams', '{}'::jsonb)) r;
end $$;
revoke all on function public.my_notification_texts(text) from public, anon;
grant execute on function public.my_notification_texts(text) to authenticated;
