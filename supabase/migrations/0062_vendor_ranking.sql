-- Auto-ranking: every vendor gets a 0-100 score from their stars, finished jobs and cancellations, plus a temporary bonus while new.
-- The Master sets the weights and can pin up to 5 vendors to the top of the front page. Every change is logged.
create table ranking_settings (
  id boolean primary key default true check (id),
  weight_stars integer not null default 50 check (weight_stars between 0 and 100),
  weight_completed integer not null default 30 check (weight_completed between 0 and 100),
  weight_cancel_penalty integer not null default 20 check (weight_cancel_penalty between 0 and 100),
  new_vendor_bonus integer not null default 10 check (new_vendor_bonus between 0 and 100),
  new_vendor_days integer not null default 30 check (new_vendor_days between 0 and 365),
  completed_cap integer not null default 50 check (completed_cap between 1 and 1000),
  max_pins integer not null default 5 check (max_pins between 0 and 20)
);
insert into ranking_settings default values;
alter table ranking_settings enable row level security;
create policy ranking_settings_master on ranking_settings for select to authenticated using (app.is_master());

create table vendor_pins (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  pinned_by uuid not null references profiles(id),
  pinned_at timestamptz not null default now()
);
alter table vendor_pins enable row level security;
create policy vendor_pins_master on vendor_pins for select to authenticated using (app.is_master());

create table ranking_log (
  id uuid primary key default gen_random_uuid(),
  actor uuid not null references profiles(id),
  action text not null,
  detail jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table ranking_log enable row level security;
create policy ranking_log_master on ranking_log for select to authenticated using (app.is_master());

grant select on ranking_settings, vendor_pins, ranking_log to authenticated;

-- The score of every approved, published vendor. Stars are smoothed (3 imaginary 4-star reviews) so one 5-star review cannot top the list.
create function app.vendor_scores() returns table (vendor_id uuid, score numeric) language sql stable security definer set search_path = public as $$
  select v.id,
    least(100, greatest(0, round(
      s.weight_stars * ((coalesce(r.rating_sum, 0) + 3 * 4.0) / (coalesce(r.review_count, 0) + 3)) / 5.0
      + s.weight_completed * least(coalesce(o.done, 0), s.completed_cap)::numeric / s.completed_cap
      - s.weight_cancel_penalty * (case when coalesce(o.done, 0) + coalesce(o.cancelled, 0) >= 5 then coalesce(o.cancelled, 0)::numeric / (o.done + o.cancelled) else 0 end)
      + (case when v.created_at > now() - make_interval(days => s.new_vendor_days) then s.new_vendor_bonus else 0 end)
    , 1)))
  from vendors v
  cross join ranking_settings s
  left join vendor_rating_stats r on r.vendor_id = v.id
  left join lateral (
    select count(*) filter (where status = 'done') as done, count(*) filter (where status = 'cancelled') as cancelled
    from orders where orders.vendor_id = v.id
  ) o on true
  where v.approved and v.published
$$;
revoke all on function app.vendor_scores() from public;

-- What the apps read: score and pin for each vendor.
create function public.search_ranks() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', p.vendor_id is not null)), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id
$$;
revoke all on function public.search_ranks() from public;
grant execute on function public.search_ranks() to anon, authenticated;

create function public.set_ranking_settings(p_stars integer, p_completed integer, p_cancel integer, p_bonus integer, p_bonus_days integer, p_cap integer, p_max_pins integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change the ranking'; end if;
  update ranking_settings set weight_stars = p_stars, weight_completed = p_completed, weight_cancel_penalty = p_cancel,
    new_vendor_bonus = p_bonus, new_vendor_days = p_bonus_days, completed_cap = p_cap, max_pins = p_max_pins;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'settings', jsonb_build_object('stars', p_stars, 'completed', p_completed, 'cancel', p_cancel, 'bonus', p_bonus, 'bonus_days', p_bonus_days, 'cap', p_cap, 'max_pins', p_max_pins));
end $$;
revoke all on function public.set_ranking_settings(integer, integer, integer, integer, integer, integer, integer) from public, anon;
grant execute on function public.set_ranking_settings(integer, integer, integer, integer, integer, integer, integer) to authenticated;

create function public.set_vendor_pin(p_vendor uuid, p_pinned boolean) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can pin a vendor'; end if;
  if p_pinned then
    if not exists (select 1 from vendors where id = p_vendor and approved and published) then raise exception 'vendor not found'; end if;
    if not exists (select 1 from vendor_pins where vendor_id = p_vendor)
       and (select count(*) from vendor_pins) >= (select max_pins from ranking_settings) then raise exception 'pin limit reached'; end if;
    insert into vendor_pins (vendor_id, pinned_by) values (p_vendor, auth.uid()) on conflict (vendor_id) do nothing;
  else
    delete from vendor_pins where vendor_id = p_vendor;
  end if;
  insert into ranking_log (actor, action, detail) values (auth.uid(), case when p_pinned then 'pin' else 'unpin' end, jsonb_build_object('vendor_id', p_vendor));
end $$;
revoke all on function public.set_vendor_pin(uuid, boolean) from public, anon;
grant execute on function public.set_vendor_pin(uuid, boolean) to authenticated;

-- The Master's preview: every vendor with the score and whether it is pinned.
create function public.ranking_preview() returns table (vendor_id uuid, shop_name text, score numeric, pinned boolean) language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can see the ranking'; end if;
  return query select sc.vendor_id, v.shop_name, sc.score, p.vendor_id is not null
    from app.vendor_scores() sc join vendors v on v.id = sc.vendor_id left join vendor_pins p on p.vendor_id = sc.vendor_id
    order by (p.vendor_id is not null) desc, sc.score desc, v.shop_name;
end $$;
revoke all on function public.ranking_preview() from public, anon;
grant execute on function public.ranking_preview() to authenticated;
