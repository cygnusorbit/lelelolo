-- The last fixed numbers in the ranking become Master settings (Admin, Ranking, Fine tuning).
alter table ranking_settings
  add column distance_points_per_km numeric not null default 2 check (distance_points_per_km between 0 and 50),
  add column prior_reviews numeric not null default 3 check (prior_reviews between 0 and 50),
  add column prior_stars numeric not null default 4 check (prior_stars between 1 and 5),
  add column text_bonus numeric not null default 0.25 check (text_bonus between 0 and 2),
  add column photo_bonus numeric not null default 0.25 check (photo_bonus between 0 and 2),
  add column repeat_weight numeric not null default 0.5 check (repeat_weight between 0 and 1),
  add column reply_min_reviews integer not null default 3 check (reply_min_reviews between 1 and 100),
  add column cancel_min_orders integer not null default 5 check (cancel_min_orders between 1 and 100),
  add column leaderboard_size integer not null default 10 check (leaderboard_size between 1 and 50);

create or replace function app.vendor_stars() returns table (vendor_id uuid, stars numeric, review_count integer, reply_rate numeric) language sql stable security definer set search_path = public as $$
  with w as (
    select r.vendor_id, r.rating, r.vendor_reply is not null as replied,
      power(0.5, greatest(extract(epoch from now() - r.created_at) / 86400.0, 0) / s.half_life_days)
        * (1 + s.text_bonus * (coalesce(char_length(btrim(r.body)), 0) > 0)::int + s.photo_bonus * (cardinality(r.photo_paths) > 0)::int)
        * (case when row_number() over (partition by r.vendor_id, r.customer_id order by r.created_at) = 1 then 1.0 else s.repeat_weight end) as wt
    from reviews r cross join ranking_settings s where r.status = 'published'
  )
  select v.id, (coalesce(sum(w.wt * w.rating), 0) + (select prior_reviews * prior_stars from ranking_settings)) / (coalesce(sum(w.wt), 0) + (select prior_reviews from ranking_settings)), count(w.vendor_id)::integer,
         case when count(w.vendor_id) >= (select reply_min_reviews from ranking_settings) then count(*) filter (where w.replied)::numeric / count(w.vendor_id) else 0 end
  from vendors v left join w on w.vendor_id = v.id
  where v.approved and v.published
  group by v.id
$$;

create or replace function app.vendor_scores() returns table (vendor_id uuid, score numeric, stars numeric, review_count integer) language sql stable security definer set search_path = public as $$
  select v.id,
    least(100, greatest(0, round(
      s.weight_stars * st.stars / 5.0
      + s.weight_reply * st.reply_rate
      + s.weight_completed * least(coalesce(o.done, 0), s.completed_cap)::numeric / s.completed_cap
      - s.weight_cancel_penalty * (case when coalesce(o.done, 0) + coalesce(o.cancelled, 0) >= s.cancel_min_orders then coalesce(o.cancelled, 0)::numeric / (o.done + o.cancelled) else 0 end)
      + (case when v.created_at > now() - make_interval(days => s.new_vendor_days) then s.new_vendor_bonus else 0 end)
    , 1))), round(st.stars, 2), st.review_count
  from vendors v
  cross join ranking_settings s
  join app.vendor_stars() st on st.vendor_id = v.id
  left join lateral (
    select count(*) filter (where status = 'done') as done, count(*) filter (where status = 'cancelled') as cancelled
    from orders where orders.vendor_id = v.id
  ) o on true
  where v.approved and v.published
$$;

-- p_limit null means the Master's leaderboard_size.
create or replace function public.leaderboard(p_category uuid default null, p_franchise uuid default null, p_limit integer default 10)
returns table (place integer, vendor_id uuid, shop_name text, stars numeric, review_count integer) language sql stable security definer set search_path = public as $$
  select (row_number() over (order by sc.stars desc, sc.review_count desc, v.id))::integer, v.id, v.shop_name, sc.stars, sc.review_count
  from app.vendor_scores() sc join vendors v on v.id = sc.vendor_id cross join ranking_settings s
  where sc.review_count >= s.badge_min_reviews and (p_category is null or v.category_id = p_category) and (p_franchise is null or v.franchise_id = p_franchise)
  order by 1 limit least(greatest(coalesce(p_limit, (select leaderboard_size from ranking_settings)), 1), 50)
$$;

create or replace function public.search_ranks() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', (p.vendor_id is not null or fp.vendor_id is not null), 'top_rated', t.vendor_id is not null,
    'sponsored', sp.vendor_id is not null, 'distance_points', (select distance_points_per_km from ranking_settings))), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
  left join franchise_pins fp on fp.vendor_id = sc.vendor_id and fp.franchise_id = app.my_franchise()
  left join sponsored_vendors sp on sp.vendor_id = sc.vendor_id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
    and (sp.country_id is null or sp.country_id = (select f.country_id from franchises f where f.id = app.my_franchise()))
$$;

create function public.set_ranking_tuning(p_distance numeric, p_prior_reviews numeric, p_prior_stars numeric, p_text numeric, p_photo numeric, p_repeat numeric,
  p_reply_min integer, p_cancel_min integer, p_board integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change the ranking'; end if;
  update ranking_settings set distance_points_per_km = p_distance, prior_reviews = p_prior_reviews, prior_stars = p_prior_stars, text_bonus = p_text, photo_bonus = p_photo,
    repeat_weight = p_repeat, reply_min_reviews = p_reply_min, cancel_min_orders = p_cancel_min, leaderboard_size = p_board;
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'settings', jsonb_build_object('distance', p_distance, 'prior_reviews', p_prior_reviews, 'prior_stars', p_prior_stars,
    'text', p_text, 'photo', p_photo, 'repeat', p_repeat, 'reply_min', p_reply_min, 'cancel_min', p_cancel_min, 'board', p_board));
end $$;
revoke all on function public.set_ranking_tuning(numeric, numeric, numeric, numeric, numeric, numeric, integer, integer, integer) from public, anon;
grant execute on function public.set_ranking_tuning(numeric, numeric, numeric, numeric, numeric, numeric, integer, integer, integer) to authenticated;
