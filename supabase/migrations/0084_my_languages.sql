-- The languages the apps offer on the Language page: the languages of the caller's Country, in the Master's order.
-- Someone with no Country (or not signed in) gets every language the Master switched on.
create function public.my_languages() returns table (code text, name_en text, native_name text, right_to_left boolean, "position" integer)
language sql stable security definer set search_path = public as $$
  select * from public.languages_for_franchise(case when auth.uid() is null then null else app.my_franchise() end)
$$;
revoke all on function public.my_languages() from public;
grant execute on function public.my_languages() to anon, authenticated;
