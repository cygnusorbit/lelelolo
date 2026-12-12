-- Phase 22A: provider earnings, customer list with rebook reminders, shop visit counter. Needs 0028 (the Pro switch).
-- The four totals are for every provider. The daily chart, visits, best sellers, the customer list and rebook reminders are Pro tools (open to all while everyone is Pro).
-- Money here is what customers paid for finished jobs: the price locked at order time (already after any coupon) plus approved extras.
-- No platform fee is subtracted: all fee plans are free until Stripe Billing (Phase 25).
-- A job counts on the day it was booked for, or the day it was placed when it was not booked, in the franchise's time zone.

create table shop_visits (
  vendor_id uuid not null references vendors(id) on delete cascade,
  day date not null,
  visits integer not null default 0 check (visits >= 0),
  primary key (vendor_id, day)
);
alter table shop_visits enable row level security;
revoke all on shop_visits from anon, authenticated;

create table rebook_reminders (
  vendor_id uuid not null references vendors(id) on delete cascade,
  customer_id uuid not null references profiles(id) on delete cascade,
  sent_at timestamptz not null default now(),
  primary key (vendor_id, customer_id)
);
alter table rebook_reminders enable row level security;
revoke all on rebook_reminders from anon, authenticated;

-- One visit counted. No viewer is recorded: the apps and the web page send it at most once a day per shop per device.
-- A provider looking at their own shop is not counted. Unknown or unpublished shops are ignored.
create function public.record_shop_visit(p_vendor uuid) returns void language plpgsql security definer set search_path = public as $$
declare tz text;
begin
  if p_vendor is null or p_vendor = auth.uid() then return; end if;
  select f.timezone into tz from vendors v join franchises f on f.id = v.franchise_id where v.id = p_vendor and v.approved and v.published;
  if tz is null then return; end if;
  insert into shop_visits (vendor_id, day, visits) values (p_vendor, (now() at time zone tz)::date, 1)
  on conflict (vendor_id, day) do update set visits = shop_visits.visits + 1;
end $$;
revoke all on function public.record_shop_visit(uuid) from public;
grant execute on function public.record_shop_visit(uuid) to anon, authenticated;

-- The caller's own numbers. p_days = how many days the daily series covers (1 to 90).
create function public.my_earnings(p_days integer default 30) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); tz text; today date; n integer := least(greatest(coalesce(p_days, 30), 1), 90); r jsonb; pro boolean;
begin
  if uid is null then raise exception 'sign in first'; end if;
  select f.timezone into tz from vendors v join franchises f on f.id = v.franchise_id where v.id = uid;
  if tz is null then raise exception 'only providers can see earnings'; end if;
  today := (now() at time zone tz)::date;
  pro := app.is_pro(uid);
  with done as (
    select o.id, o.locked_price_minor + o.approved_extras_minor as amount, (coalesce(o.booked_start, o.created_at) at time zone tz)::date as day
    from orders o where o.vendor_id = uid and o.status = 'done'
  ), visits as (
    select day, visits from shop_visits where vendor_id = uid and day > today - n
  )
  select jsonb_build_object(
    'today', (select jsonb_build_object('jobs', count(*), 'amount_minor', coalesce(sum(amount), 0)) from done where day = today),
    'week', (select jsonb_build_object('jobs', count(*), 'amount_minor', coalesce(sum(amount), 0)) from done where day > today - 7),
    'month', (select jsonb_build_object('jobs', count(*), 'amount_minor', coalesce(sum(amount), 0)) from done where day > today - 30),
    'total', (select jsonb_build_object('jobs', count(*), 'amount_minor', coalesce(sum(amount), 0)) from done),
    'cancelled_month', (select count(*) from orders o where o.vendor_id = uid and o.status = 'cancelled' and (coalesce(o.booked_start, o.created_at) at time zone tz)::date > today - 30),
    'pro', pro,
    'days', case when not pro then '[]'::jsonb else coalesce((select jsonb_agg(jsonb_build_object('day', g.d, 'jobs', coalesce(x.jobs, 0), 'amount_minor', coalesce(x.amount, 0), 'visits', coalesce(vi.visits, 0)) order by g.d)
                      from generate_series(today - (n - 1), today, interval '1 day') as g(d)
                      left join (select day, count(*) as jobs, sum(amount) as amount from done group by day) x on x.day = g.d::date
                      left join visits vi on vi.day = g.d::date), '[]'::jsonb) end,
    'visits_month', case when not pro then 0 else coalesce((select sum(visits) from shop_visits where vendor_id = uid and day > today - 30), 0) end,
    'best_sellers', case when not pro then '[]'::jsonb else coalesce((select jsonb_agg(b order by (b->>'quantity')::int desc, b->>'title') from (
        select jsonb_build_object('title', i.title, 'quantity', sum(i.quantity), 'amount_minor', sum(i.price_minor::bigint * i.quantity)) as b
        from order_items i join orders o on o.id = i.order_id where o.vendor_id = uid and o.status = 'done' group by i.title order by sum(i.quantity) desc, i.title limit 5) s), '[]'::jsonb) end
  ) into r;
  return r;
end $$;
revoke all on function public.my_earnings(integer) from public, anon;
grant execute on function public.my_earnings(integer) to authenticated;

-- The people who have had a finished job from the caller, most recent first (200 at most).
create function public.my_customers() returns jsonb language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); r jsonb;
begin
  if uid is null or not exists (select 1 from vendors where id = uid) then raise exception 'only providers can see customers'; end if;
  if not app.is_pro(uid) then raise exception 'this is a Pro feature'; end if;
  select coalesce(jsonb_agg(c order by c->>'last_order_at' desc), '[]'::jsonb) into r from (
    select jsonb_build_object(
      'customer_id', o.customer_id, 'name', coalesce(nullif(btrim(p.display_name), ''), ''), 'jobs', count(*),
      'spent_minor', sum(o.locked_price_minor + o.approved_extras_minor), 'last_order_at', max(coalesce(o.booked_start, o.created_at)),
      'last_reminder_at', rr.sent_at,
      'can_remind', (rr.sent_at is null or rr.sent_at <= now() - interval '14 days')
                    and not exists (select 1 from user_blocks b where (b.blocker_id = o.customer_id and b.blocked_id = uid) or (b.blocker_id = uid and b.blocked_id = o.customer_id))
    ) as c
    from orders o join profiles p on p.id = o.customer_id
    left join rebook_reminders rr on rr.vendor_id = uid and rr.customer_id = o.customer_id
    where o.vendor_id = uid and o.status = 'done'
    group by o.customer_id, p.display_name, rr.sent_at
    order by max(coalesce(o.booked_start, o.created_at)) desc limit 200) s;
  return r;
end $$;
revoke all on function public.my_customers() from public, anon;
grant execute on function public.my_customers() to authenticated;

-- One push to a returning customer (sent as a "promotions" notification, so the customer can switch it off in notification settings): at most once in 14 days per customer, only for people with a finished job, never to someone who blocked the provider.
create function public.send_rebook_reminder(p_customer uuid) returns void language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); shop text; last_sent timestamptz;
begin
  select shop_name into shop from vendors where id = uid;
  if shop is null then raise exception 'only providers can send reminders'; end if;
  if not app.is_pro(uid) then raise exception 'this is a Pro feature'; end if;
  if not exists (select 1 from orders where vendor_id = uid and customer_id = p_customer and status = 'done') then raise exception 'this person is not your customer yet'; end if;
  if exists (select 1 from user_blocks b where (b.blocker_id = p_customer and b.blocked_id = uid) or (b.blocker_id = uid and b.blocked_id = p_customer)) then raise exception 'this person cannot be reminded'; end if;
  select sent_at into last_sent from rebook_reminders where vendor_id = uid and customer_id = p_customer;
  if last_sent is not null and last_sent > now() - interval '14 days' then raise exception 'you reminded this person recently'; end if;
  insert into rebook_reminders (vendor_id, customer_id) values (uid, p_customer)
  on conflict (vendor_id, customer_id) do update set sent_at = now();
  perform app.queue_push(p_customer, shop || ' would love to see you again', 'Tap to book your next time.', shop || ' ยินดีให้บริการคุณอีกครั้ง', 'แตะเพื่อจองครั้งถัดไป', jsonb_build_object('shopId', uid, 'kind', 'promotions'));
end $$;
revoke all on function public.send_rebook_reminder(uuid) from public, anon;
grant execute on function public.send_rebook_reminder(uuid) to authenticated;
