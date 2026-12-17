-- Review ranking: stars count more when recent and when the review has text or photos, a repeat reviewer counts half,
-- vendors who reply get a small bonus, "Most relevant" also prefers reviews with photos, and the best vendors per category and territory get a "Top rated" badge.
alter table ranking_settings
  add column weight_reply integer not null default 5 check (weight_reply between 0 and 100),
  add column half_life_days integer not null default 180 check (half_life_days between 1 and 3650),
  add column badge_top_n integer not null default 3 check (badge_top_n between 0 and 50),
  add column badge_min_reviews integer not null default 3 check (badge_min_reviews between 1 and 1000);

-- Weighted stars: each review weighs (recency) x (1 + 0.25 for text + 0.25 for photos) x (1, or 0.5 for a customer's second and later review of the same vendor).
-- Three imaginary 4-star reviews are added so one review cannot decide a ranking.
create function app.vendor_stars() returns table (vendor_id uuid, stars numeric, review_count integer, reply_rate numeric) language sql stable security definer set search_path = public as $$
  with w as (
    select r.vendor_id, r.rating, r.vendor_reply is not null as replied,
      power(0.5, greatest(extract(epoch from now() - r.created_at) / 86400.0, 0) / s.half_life_days)
        * (1 + 0.25 * (coalesce(char_length(btrim(r.body)), 0) > 0)::int + 0.25 * (cardinality(r.photo_paths) > 0)::int)
        * (case when row_number() over (partition by r.vendor_id, r.customer_id order by r.created_at) = 1 then 1.0 else 0.5 end) as wt
    from reviews r cross join ranking_settings s where r.status = 'published'
  )
  select v.id, (coalesce(sum(w.wt * w.rating), 0) + 3 * 4.0) / (coalesce(sum(w.wt), 0) + 3), count(w.vendor_id)::integer,
         case when count(w.vendor_id) >= 3 then count(*) filter (where w.replied)::numeric / count(w.vendor_id) else 0 end
  from vendors v left join w on w.vendor_id = v.id
  where v.approved and v.published
  group by v.id
$$;
revoke all on function app.vendor_stars() from public;

drop function public.ranking_preview();
drop function public.search_ranks();
drop function app.vendor_scores();

create function app.vendor_scores() returns table (vendor_id uuid, score numeric, stars numeric, review_count integer) language sql stable security definer set search_path = public as $$
  select v.id,
    least(100, greatest(0, round(
      s.weight_stars * st.stars / 5.0
      + s.weight_reply * st.reply_rate
      + s.weight_completed * least(coalesce(o.done, 0), s.completed_cap)::numeric / s.completed_cap
      - s.weight_cancel_penalty * (case when coalesce(o.done, 0) + coalesce(o.cancelled, 0) >= 5 then coalesce(o.cancelled, 0)::numeric / (o.done + o.cancelled) else 0 end)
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
revoke all on function app.vendor_scores() from public;

-- The best vendors in each category of each territory, by weighted stars (ties: more reviews). Only vendors with enough reviews can win.
create function app.top_rated_ids() returns table (vendor_id uuid) language sql stable security definer set search_path = public as $$
  select x.id from (
    select v.id, row_number() over (partition by v.franchise_id, v.category_id order by sc.stars desc, sc.review_count desc, v.id) as place
    from app.vendor_scores() sc join vendors v on v.id = sc.vendor_id cross join ranking_settings s
    where sc.review_count >= s.badge_min_reviews
  ) x cross join ranking_settings s where x.place <= s.badge_top_n
$$;
revoke all on function app.top_rated_ids() from public;

create function public.search_ranks() returns jsonb language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', sc.vendor_id, 'score', sc.score, 'pinned', p.vendor_id is not null, 'top_rated', t.vendor_id is not null)), '[]'::jsonb)
  from app.vendor_scores() sc left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
$$;
revoke all on function public.search_ranks() from public;
grant execute on function public.search_ranks() to anon, authenticated;

-- A public leaderboard of weighted stars, for a category and/or territory (franchise).
create function public.leaderboard(p_category uuid default null, p_franchise uuid default null, p_limit integer default 10)
returns table (place integer, vendor_id uuid, shop_name text, stars numeric, review_count integer) language sql stable security definer set search_path = public as $$
  select (row_number() over (order by sc.stars desc, sc.review_count desc, v.id))::integer, v.id, v.shop_name, sc.stars, sc.review_count
  from app.vendor_scores() sc join vendors v on v.id = sc.vendor_id cross join ranking_settings s
  where sc.review_count >= s.badge_min_reviews and (p_category is null or v.category_id = p_category) and (p_franchise is null or v.franchise_id = p_franchise)
  order by 1 limit least(greatest(p_limit, 1), 50)
$$;
revoke all on function public.leaderboard(uuid, uuid, integer) from public;
grant execute on function public.leaderboard(uuid, uuid, integer) to anon, authenticated;

create function public.ranking_preview() returns table (vendor_id uuid, shop_name text, score numeric, pinned boolean, stars numeric, review_count integer, top_rated boolean) language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can see the ranking'; end if;
  return query select sc.vendor_id, v.shop_name, sc.score, p.vendor_id is not null, sc.stars, sc.review_count, t.vendor_id is not null
    from app.vendor_scores() sc join vendors v on v.id = sc.vendor_id left join vendor_pins p on p.vendor_id = sc.vendor_id left join app.top_rated_ids() t on t.vendor_id = sc.vendor_id
    order by (p.vendor_id is not null) desc, sc.score desc, v.shop_name;
end $$;
revoke all on function public.ranking_preview() from public, anon;
grant execute on function public.ranking_preview() to authenticated;

drop function public.set_ranking_settings(integer, integer, integer, integer, integer, integer, integer);
create function public.set_ranking_settings(p_stars integer, p_completed integer, p_cancel integer, p_bonus integer, p_bonus_days integer, p_cap integer, p_max_pins integer,
  p_reply integer default null, p_half_life integer default null, p_top_n integer default null, p_min_reviews integer default null) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master can change the ranking'; end if;
  update ranking_settings set weight_stars = p_stars, weight_completed = p_completed, weight_cancel_penalty = p_cancel,
    new_vendor_bonus = p_bonus, new_vendor_days = p_bonus_days, completed_cap = p_cap, max_pins = p_max_pins,
    weight_reply = coalesce(p_reply, weight_reply), half_life_days = coalesce(p_half_life, half_life_days),
    badge_top_n = coalesce(p_top_n, badge_top_n), badge_min_reviews = coalesce(p_min_reviews, badge_min_reviews);
  insert into ranking_log (actor, action, detail) values (auth.uid(), 'settings', jsonb_build_object('stars', p_stars, 'completed', p_completed, 'cancel', p_cancel, 'bonus', p_bonus, 'bonus_days', p_bonus_days, 'cap', p_cap, 'max_pins', p_max_pins,
    'reply', p_reply, 'half_life', p_half_life, 'top_n', p_top_n, 'min_reviews', p_min_reviews));
end $$;
revoke all on function public.set_ranking_settings(integer, integer, integer, integer, integer, integer, integer, integer, integer, integer, integer) from public, anon;
grant execute on function public.set_ranking_settings(integer, integer, integer, integer, integer, integer, integer, integer, integer, integer, integer) to authenticated;

-- "Most relevant": most helpful first, then reviews with photos, then reviews with text, then newest.
create or replace function public.vendor_reviews(p_vendor uuid, p_sort text default 'relevant', p_stars integer default null,
                                      p_with_photos boolean default false, p_tag text default null, p_limit integer default 20, p_offset integer default 0)
returns table (id uuid, rating smallint, body text, tags text[], photo_paths text[], helpful_count integer, vendor_reply text,
               vendor_replied_at timestamptz, created_at timestamptz, reviewer_name text, reviewer_review_count integer, voted_by_me boolean)
language plpgsql stable security definer set search_path = public as $$
begin
  if p_sort not in ('relevant', 'newest', 'highest', 'lowest') then raise exception 'unknown sort'; end if;
  if not exists (select 1 from vendors v where v.id = p_vendor and v.approved and v.published) then return; end if;
  return query
  select r.id, r.rating, r.body, r.tags, r.photo_paths, r.helpful_count, r.vendor_reply, r.vendor_replied_at, r.created_at,
         nullif(split_part(btrim(coalesce(p.display_name, '')), ' ', 1), ''),
         (select count(*)::integer from reviews x where x.customer_id = r.customer_id and x.status = 'published'),
         exists (select 1 from review_votes rv where rv.review_id = r.id and rv.user_id = auth.uid())
  from reviews r join profiles p on p.id = r.customer_id
  where r.vendor_id = p_vendor and r.status = 'published'
    and (p_stars is null or r.rating = p_stars)
    and (not p_with_photos or cardinality(r.photo_paths) > 0)
    and (p_tag is null or p_tag = any (r.tags))
  order by
    case when p_sort = 'highest' then r.rating end desc nulls last,
    case when p_sort = 'lowest' then r.rating end asc nulls last,
    case when p_sort = 'relevant' then r.helpful_count end desc nulls last,
    case when p_sort = 'relevant' then (cardinality(r.photo_paths) > 0) end desc nulls last,
    case when p_sort = 'relevant' then (r.body is not null) end desc nulls last,
    r.created_at desc
  limit least(greatest(p_limit, 1), 50) offset greatest(p_offset, 0);
end $$;
