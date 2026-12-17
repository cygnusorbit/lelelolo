-- The language a person's territory's country opens the apps in, when the person has not picked one themselves.
create function public.my_default_language() returns text
language sql stable security definer set search_path = public as $$
  select c.default_language from franchises f join countries c on c.id = f.country_id where f.id = app.my_franchise()
$$;
revoke all on function public.my_default_language() from public, anon;
grant execute on function public.my_default_language() to authenticated;
