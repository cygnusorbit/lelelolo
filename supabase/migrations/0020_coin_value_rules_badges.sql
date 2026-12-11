-- Phase 15: coin value, reward rule conditions and budgets, badges (MASTER_PLAN section 6 "Tokens" and Release 1 "Rewards engine").
--
-- Coin value: token_rates keeps every rate the Master ever set ("100 Coins = 1 THB" is tokens 100, fiat_minor 100). A new ledger
-- entry records its baht value at the rate in force at that moment, so history keeps its value; entries made before any rate
-- stay at 0. Coins stay earn-only and closed-loop (not bought, cashed out or sent); spending them comes with Release 1.5.
-- Coins are valued in baht while Bangkok is the only market; a currency per country comes with Release 6.
-- Reward rules: optional area (franchise), start and end dates, minimum order value, minimum review rating, weekly cap,
-- total coin budget and a badge. Badges: set up by the Master, given by rules, shown on the Rewards screen.

-- ===== Badges (before reward_rules refers to them) =====
create table badges (
  code text primary key check (code ~ '^[a-z0-9_]{2,40}$'),
  name_en text not null check (char_length(btrim(name_en)) between 1 and 40),
  name_th text not null check (char_length(btrim(name_th)) between 1 and 40),
  icon text not null default 'ribbon' check (icon ~ '^[a-z0-9-]{2,40}$'),  -- an Ionicons name, drawn by the apps
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table badges enable row level security;
create policy badges_read on badges for select to anon, authenticated using (true);
create policy badges_master on badges for all to authenticated using (app.is_master()) with check (app.is_master());
grant select on badges to anon;
grant select, insert, update on badges to authenticated;

create table user_badges (
  user_id uuid not null references profiles(id) on delete cascade,
  badge_code text not null references badges(code) on delete cascade,
  rule_id uuid,
  awarded_at timestamptz not null default now(),
  primary key (user_id, badge_code)
);
alter table user_badges enable row level security;
create policy user_badges_read on user_badges for select to authenticated using (user_id = auth.uid() or app.is_master());
grant select on user_badges to authenticated;

-- ===== Coin rates =====
create table token_rates (
  id uuid primary key default gen_random_uuid(),
  token_type_id uuid not null references token_types(id) on delete cascade,
  currency char(3) not null default 'THB' check (currency ~ '^[A-Z]{3}$'),
  tokens integer not null check (tokens between 1 and 1000000),          -- this many tokens ...
  fiat_minor integer not null check (fiat_minor between 0 and 100000000), -- ... are worth this much (satang for THB)
  starts_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  created_by uuid references profiles(id) on delete set null,
  unique (token_type_id, currency, starts_at)
);
alter table token_rates enable row level security;
create policy token_rates_read on token_rates for select to anon, authenticated using (true);
grant select on token_rates to anon, authenticated;
revoke insert, update, delete on token_rates from anon, authenticated;

-- Value of an amount of tokens at a moment (rounded down to whole satang); 0 when no rate was in force.
create function app.token_value_minor(p_token uuid, p_amount integer, p_currency text, p_at timestamptz) returns integer
language sql stable set search_path = public as $$
  select coalesce((
    select floor(p_amount::numeric * r.fiat_minor / r.tokens)::integer
    from token_rates r
    where r.token_type_id = p_token and r.currency = p_currency and r.starts_at <= p_at
    order by r.starts_at desc limit 1), 0)
$$;

create function app.coin_rate_exists(p_at timestamptz) returns boolean
language sql stable set search_path = public as $$
  select exists (select 1 from token_rates r join token_types t on t.id = r.token_type_id where t.code = 'COIN' and r.currency = 'THB' and r.starts_at <= p_at)
$$;

-- Every new ledger entry that earns tokens records their value at that moment (whatever function wrote it).
create function app.ledger_fiat_value() returns trigger
language plpgsql set search_path = public as $$
begin
  if new.fiat_value_minor = 0 and new.amount > 0 then
    new.fiat_value_minor := app.token_value_minor(new.token_type_id, new.amount, 'THB', coalesce(new.created_at, now()));
  end if;
  return new;
end $$;
create trigger token_ledger_fiat_value before insert on token_ledger for each row execute function app.ledger_fiat_value();

-- Master: set the coin rate from now (or from a later moment). Old rates are kept; a rate cannot start in the past.
create function public.set_coin_rate(p_tokens integer, p_fiat_minor integer, p_starts_at timestamptz default null) returns void
language plpgsql security definer set search_path = public as $$
declare coin uuid; v_at timestamptz := coalesce(p_starts_at, now());
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  select id into coin from token_types where code = 'COIN';
  if coin is null then raise exception 'set up coins first'; end if;
  if p_tokens is null or p_tokens not between 1 and 1000000 or p_fiat_minor is null or p_fiat_minor not between 0 and 100000000 then raise exception 'value out of range'; end if;
  if v_at < now() - interval '1 minute' then raise exception 'a rate cannot start in the past'; end if;
  insert into token_rates (token_type_id, currency, tokens, fiat_minor, starts_at, created_by) values (coin, 'THB', p_tokens, p_fiat_minor, v_at, auth.uid());
end $$;

-- Master: remove a rate that has not started yet (a rate already in force is history and stays).
create function public.cancel_coin_rate(p_rate uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  delete from token_rates where id = p_rate and starts_at > now();
  if not found then raise exception 'only a rate that has not started can be removed'; end if;
end $$;

-- ===== Reward rule conditions =====
alter table reward_rules
  add column franchise_id uuid references franchises(id) on delete cascade,  -- null = every area
  add column starts_at timestamptz,
  add column ends_at timestamptz,
  add column min_order_minor integer check (min_order_minor is null or min_order_minor >= 0),
  add column min_rating integer check (min_rating is null or min_rating between 1 and 5),
  add column weekly_cap integer check (weekly_cap is null or weekly_cap >= 1),
  add column budget_coins integer check (budget_coins is null or budget_coins >= 1),
  add column badge_code text references badges(code) on delete set null,
  add constraint reward_rules_dates check (ends_at is null or starts_at is null or ends_at > starts_at),
  add constraint reward_rules_gives_something check (coins > 0 or xp > 0 or badge_code is not null);
-- One active rule per action and audience for each area (and one for "every area").
drop index reward_rules_one_active;
create unique index reward_rules_one_active on reward_rules (action, audience, coalesce(franchise_id, '00000000-0000-0000-0000-000000000000'::uuid)) where active;

alter table token_ledger add column rule_id uuid references reward_rules(id) on delete set null;
create index token_ledger_rule on token_ledger (rule_id) where rule_id is not null;

-- Awarding. Same signature and guards as 0016 (held rewards, XP, 20 rewards a day), plus: the rule for the person's own area wins
-- over the rule for every area; dates; minimum order value and review rating (both need the order); weekly cap; total budget; badge.
create or replace function app.award(p_user uuid, p_action text, p_audience text, p_order uuid default null) returns void
language plpgsql security definer set search_path = public as $$
declare
  coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action; held boolean; f uuid;
  v_total integer; v_rating integer; v_given integer;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select franchise_id into f from profiles where id = p_user;
  select * into r from reward_rules
    where active and action = p_action and audience = p_audience and (franchise_id is null or franchise_id = f)
      and (starts_at is null or starts_at <= now()) and (ends_at is null or ends_at > now())
    order by franchise_id is null
    limit 1;
  if r.id is null or (r.coins <= 0 and r.xp <= 0 and r.badge_code is null) then return; end if;
  if r.min_order_minor is not null then
    select o.locked_price_minor + o.approved_extras_minor into v_total from orders o where o.id = p_order;
    if v_total is null or v_total < r.min_order_minor then return; end if;
  end if;
  if r.min_rating is not null then
    select rv.rating into v_rating from reviews rv where rv.order_id = p_order;
    if v_rating is null or v_rating < r.min_rating then return; end if;
  end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag and status <> 'reversed') then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  if r.weekly_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and status <> 'reversed' and created_at >= date_trunc('week', now())) >= r.weekly_cap then return; end if;
  if r.budget_coins is not null then
    select coalesce(sum(amount), 0) into v_given from token_ledger where rule_id = r.id and status <> 'reversed';
    if v_given + r.coins > r.budget_coins then return; end if;
  end if;
  if (select count(*) from token_ledger where user_id = p_user and reason like 'reward:%' and status <> 'reversed' and created_at >= date_trunc('day', now())) >= 20 then
    perform app.flag_reward(p_user, 'daily_limit', p_action);
    return;
  end if;
  if r.coins > 0 or r.xp > 0 then
    held := r.hold_days > 0 and p_order is not null;
    insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason, status, release_at, order_id, xp, rule_id)
    values (p_user, coin, r.coins, 0, tag, case when held then 'pending' else 'granted' end, case when held then now() + (r.hold_days || ' days')::interval end, p_order, r.xp, r.id);
    if not held then perform app.add_xp(p_user, r.xp); end if;
  end if;
  if r.badge_code is not null then
    insert into user_badges (user_id, badge_code, rule_id) values (p_user, r.badge_code, r.id) on conflict do nothing;
  end if;
end $$;

-- Review rewards now name their order, so "minimum rating" can be checked and held rewards follow the order's disputes.
-- Body as in 0012; only the three award calls changed (they pass o.id).
create or replace function public.submit_review(p_order uuid, p_rating integer, p_body text, p_tags text[], p_photo_paths text[]) returns uuid
language plpgsql security definer set search_path = public as $$
declare
  o orders%rowtype;
  v_body text := nullif(btrim(coalesce(p_body, '')), '');
  v_tags text[] := coalesce(p_tags, '{}');
  v_photos text[] := coalesce(p_photo_paths, '{}');
  rid uuid;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null or o.customer_id <> auth.uid() then raise exception 'order not found'; end if;
  if o.status <> 'done' then raise exception 'you can review an order after it is done'; end if;
  if exists (select 1 from reviews where order_id = p_order) then raise exception 'this order already has a review'; end if;
  if p_rating is null or p_rating not between 1 and 5 then raise exception 'rating must be 1 to 5'; end if;
  if v_body is not null and char_length(v_body) > 2000 then raise exception 'the review is too long'; end if;
  if cardinality(v_tags) > 5 then raise exception 'use at most 5 tags'; end if;
  if exists (select 1 from unnest(v_tags) as t(tag) group by tag having count(*) > 1) then raise exception 'tags must not repeat'; end if;
  if exists (select 1 from unnest(v_tags) as t(tag) where not exists (select 1 from review_tag_codes c where c.code = t.tag and c.active)) then
    raise exception 'unknown tag';
  end if;
  if cardinality(v_photos) > 4 then raise exception 'at most 4 photos'; end if;
  if exists (select 1 from unnest(v_photos) as t(path) where t.path !~ ('^' || auth.uid()::text || '/[A-Za-z0-9._-]{1,100}$')) then
    raise exception 'photos must be in your own folder';
  end if;
  insert into reviews (franchise_id, order_id, vendor_id, customer_id, rating, body, tags, photo_paths)
  values (o.franchise_id, o.id, o.vendor_id, o.customer_id, p_rating, v_body, v_tags, v_photos)
  returning id into rid;
  -- Coins follow the rules the Master set (no rule means no coins).
  perform app.award(o.customer_id, 'review_written', 'customer', o.id);
  if cardinality(v_photos) > 0 then perform app.award(o.customer_id, 'review_with_photo', 'customer', o.id); end if;
  if p_rating = 5 then perform app.award(o.vendor_id, 'review_5_star', 'vendor', o.id); end if;
  return rid;
end $$;

-- Progress now also says what the coins are worth (null until the Master sets a rate) and which badges the person has.
create or replace function public.my_progress() returns jsonb language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); x integer; lvl integer; v_coins integer; coin uuid;
begin
  if u is null then raise exception 'sign in first'; end if;
  perform app.release_user_rewards(u);
  select coalesce(xp, 0) into x from user_xp where user_id = u;
  x := coalesce(x, 0);
  lvl := app.level_for(x);
  v_coins := coalesce((select sum(amount) from token_ledger where user_id = u and status = 'granted'), 0);
  select id into coin from token_types where code = 'COIN';
  return jsonb_build_object(
    'coins', v_coins,
    'pending_coins', coalesce((select sum(amount) from token_ledger where user_id = u and status = 'pending'), 0),
    'xp', x, 'level', lvl, 'xp_for_next_level', (lvl * lvl) * 100,
    'coins_value_minor', case when coin is not null and app.coin_rate_exists(now()) then app.token_value_minor(coin, v_coins, 'THB', now()) end,
    'currency', 'THB',
    'badges', coalesce((
      select jsonb_agg(jsonb_build_object('code', b.code, 'name_en', b.name_en, 'name_th', b.name_th, 'icon', b.icon, 'awarded_at', ub.awarded_at) order by ub.awarded_at desc)
      from user_badges ub join badges b on b.code = ub.badge_code where ub.user_id = u and b.active), '[]'::jsonb));
end $$;

-- ===== Access =====
revoke all on function public.set_coin_rate(integer, integer, timestamptz) from public, anon;
revoke all on function public.cancel_coin_rate(uuid) from public, anon;
grant execute on function public.set_coin_rate(integer, integer, timestamptz) to authenticated;
grant execute on function public.cancel_coin_rate(uuid) to authenticated;
revoke all on function app.ledger_fiat_value() from public, anon, authenticated;
