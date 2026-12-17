-- Ways to earn (Rewards tab, Grab IMG_5792): the active coin rules for customers, so the app can list them. The rules table itself stays Master-only.
create function public.ways_to_earn() returns table (action text, coins integer, xp integer, once_per_user boolean, daily_cap integer, hold_days integer)
language sql stable security definer set search_path = public as $$
  select r.action, r.coins, r.xp, r.once_per_user, r.daily_cap, r.hold_days
  from reward_rules r where r.active and r.audience = 'customer' and (r.coins > 0 or r.xp > 0) order by r.coins desc, r.action
$$;
grant execute on function public.ways_to_earn() to authenticated;
