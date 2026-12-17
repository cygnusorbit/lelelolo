-- My ranking (Vendor app): a Vendor sees their own score out of 100, their place, their status and how many points each part gives.
-- Plan lines: MASTER_PLAN line 179 (Recommended sort uses the ranking score) and line 277 (stars, finished jobs, cancellations, new-vendor bonus); name "My ranking" approved 2026-12-17.
-- The parts use the same settings and the same formula as app.vendor_scores() (migration 0071); a db test checks that the parts add up to the score.
-- Only the Vendor's own numbers are returned: no other Vendor's name, score or reviews.
create function public.my_ranking() returns jsonb language plpgsql stable security definer set search_path = public as $$
declare
  v vendors; s ranking_settings; st record; o record; sc record; pl record;
  p_stars numeric; p_reply numeric; p_done numeric; p_cancel numeric; p_new numeric; cancel_rate numeric;
begin
  select * into v from vendors where id = auth.uid();
  if v.id is null then raise exception 'only a vendor can see a ranking'; end if;
  if not (v.approved and v.published) then return jsonb_build_object('ranked', false); end if;
  select * into s from ranking_settings;
  select * into st from app.vendor_stars() x where x.vendor_id = v.id;
  select count(*) filter (where status = 'done') as done, count(*) filter (where status = 'cancelled') as cancelled into o from orders where vendor_id = v.id;
  select * into sc from app.vendor_scores() x where x.vendor_id = v.id;
  cancel_rate := case when o.done + o.cancelled >= s.cancel_min_orders then o.cancelled::numeric / (o.done + o.cancelled) else 0 end;
  p_stars := s.weight_stars * st.stars / 5.0;
  p_reply := s.weight_reply * st.reply_rate;
  p_done := s.weight_completed * least(o.done, s.completed_cap)::numeric / s.completed_cap;
  p_cancel := -s.weight_cancel_penalty * cancel_rate;
  p_new := case when v.created_at > now() - make_interval(days => s.new_vendor_days) then s.new_vendor_bonus else 0 end;
  -- place among the approved, published Vendors of the same service in the same territory, by the same score the Recommended sort uses (a tie shares a place)
  select 1 + count(*) filter (where x.score > sc.score) as place, count(*) as total into pl
    from app.vendor_scores() x join vendors w on w.id = x.vendor_id where w.franchise_id = v.franchise_id and w.category_id is not distinct from v.category_id;
  return jsonb_build_object(
    'ranked', true, 'score', sc.score, 'place', pl.place, 'of', pl.total,
    'top_rated', exists (select 1 from app.top_rated_ids() t where t.vendor_id = v.id),
    'pinned', exists (select 1 from vendor_pins p where p.vendor_id = v.id) or exists (select 1 from franchise_pins f where f.vendor_id = v.id and f.franchise_id = v.franchise_id),
    'sponsored', exists (select 1 from sponsored_vendors sp where sp.vendor_id = v.id and sp.starts_at <= now() and (sp.ends_at is null or sp.ends_at > now())
      and (sp.country_id is null or sp.country_id = (select f.country_id from franchises f where f.id = v.franchise_id))),
    'stars', round(st.stars, 2), 'review_count', st.review_count, 'reply_rate', round(st.reply_rate, 2),
    'done', o.done, 'cancelled', o.cancelled, 'completed_cap', s.completed_cap,
    'points', jsonb_build_object('stars', round(p_stars, 1), 'replies', round(p_reply, 1), 'finished_jobs', round(p_done, 1), 'cancellations', round(p_cancel, 1), 'new_vendor', round(p_new, 1)));
end $$;
revoke all on function public.my_ranking() from public, anon;
grant execute on function public.my_ranking() to authenticated;
