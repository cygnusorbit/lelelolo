-- 0007: rewards (coins), affiliates and referrals, and the master/franchise admin functions the website uses.
-- Everything money-like is written only by functions below; apps and the website cannot insert into these tables directly.

-- ===== Master manages franchises and who runs them =====
create policy franchises_master_write on franchises for all to authenticated
  using (app.is_master()) with check (app.is_master());

-- Master gives someone a franchise-staff, affiliate or customer role. Providers and the master account itself are never changed here.
create function public.set_user_role(p_user uuid, p_role app.user_role, p_franchise uuid) returns void
language plpgsql security definer set search_path = public as $$
declare target profiles%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can change roles'; end if;
  if p_role not in ('franchise', 'affiliate', 'customer') then raise exception 'this role cannot be set here'; end if;
  select * into target from profiles where id = p_user;
  if target.id is null then raise exception 'user not found'; end if;
  if target.role not in ('customer', 'franchise', 'affiliate') then raise exception 'this account type cannot be changed'; end if;
  if p_role = 'franchise' then
    if p_franchise is null or not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
    update profiles set role = 'franchise', franchise_id = p_franchise where id = p_user;
  else
    update profiles set role = p_role where id = p_user;
  end if;
end $$;

-- ===== Rewards =====
-- One active rule per action and audience. The Master creates the COIN token type and the rules in the admin website.
create unique index reward_rules_one_active on reward_rules (action, audience) where active;

-- Gives coins for an action if an active rule says so. Honours once_per_user and daily_cap (max awards per day, UTC).
-- Does nothing when no COIN token type exists yet, so rewards are off until the Master turns them on.
create function app.award(p_user uuid, p_action text, p_audience text) returns void
language plpgsql security definer set search_path = public as $$
declare coin uuid; r reward_rules%rowtype; tag text := 'reward:' || p_action;
begin
  select id into coin from token_types where code = 'COIN' and earnable;
  if coin is null then return; end if;
  select * into r from reward_rules where active and action = p_action and audience = p_audience;
  if r.id is null or r.coins <= 0 then return; end if;
  if r.once_per_user and exists (select 1 from token_ledger where user_id = p_user and reason = tag) then return; end if;
  if r.daily_cap is not null and (select count(*) from token_ledger where user_id = p_user and reason = tag and created_at >= date_trunc('day', now())) >= r.daily_cap then return; end if;
  insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values (p_user, coin, r.coins, 0, tag);
end $$;
revoke all on function app.award(uuid, text, text) from public, anon, authenticated;

-- ===== Affiliates and referrals (docs/MASTER_PLAN.md: the Master approves affiliates; providers who sign up with a code are linked
-- to the affiliate; when they pay a subscription the affiliate earns a commission that is pending, then approved, then paid manually) =====
create table affiliates (
  id uuid primary key references profiles(id),
  franchise_id uuid not null references franchises(id),
  code text not null unique check (code ~ '^[A-Z0-9]{6,12}$'),
  approved boolean not null default false,                                       -- the code works only after the Master approves
  commission_bps integer not null default 0 check (commission_bps between 0 and 2000), -- 100 = 1%
  created_at timestamptz not null default now()
);
create table referrals (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  referred_user_id uuid not null unique references profiles(id), -- first code used wins: one affiliate per sign-up
  created_at timestamptz not null default now(),
  check (affiliate_id <> referred_user_id)
);
create table affiliate_commissions (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  referral_id uuid not null references referrals(id),
  source text not null unique,                 -- the payment this came from (for example an invoice id): one commission per payment
  payment_minor integer not null check (payment_minor > 0),
  amount_minor integer not null check (amount_minor > 0),
  status text not null default 'pending' check (status in ('pending', 'approved', 'paid', 'void')),
  created_at timestamptz not null default now(),
  approved_at timestamptz,
  paid_at timestamptz
);
alter table affiliates enable row level security;
alter table referrals enable row level security;
alter table affiliate_commissions enable row level security;

create policy affiliates_read on affiliates for select to authenticated
  using (id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy referrals_read on referrals for select to authenticated
  using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy commissions_read on affiliate_commissions for select to authenticated
  using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
revoke insert, update, delete on affiliates, referrals, affiliate_commissions from authenticated;
grant select on affiliates, referrals, affiliate_commissions to authenticated;

-- Anyone in a franchise can apply. Returns their code; calling again returns the same code. It works once the Master approves.
create function public.apply_affiliate() returns text language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; new_code text; tries integer := 0;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.franchise_id is null then raise exception 'only people in a franchise can become affiliates'; end if;
  select code into new_code from affiliates where id = caller;
  if new_code is not null then return new_code; end if;
  loop
    new_code := upper(substr(md5(random()::text || clock_timestamp()::text || caller::text), 1, 8));
    begin
      insert into affiliates (id, franchise_id, code) values (caller, me.franchise_id, new_code);
      return new_code;
    exception when unique_violation then
      tries := tries + 1;
      if tries > 5 then raise exception 'could not create a code, please try again'; end if;
    end;
  end loop;
end $$;

-- The Master approves an affiliate and sets the commission rate (0 to 20 percent).
create function public.approve_affiliate(p_affiliate uuid, p_bps integer) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can approve affiliates'; end if;
  if p_bps is null or p_bps not between 0 and 2000 then raise exception 'rate must be between 0 and 20 percent'; end if;
  update affiliates set approved = true, commission_bps = p_bps where id = p_affiliate;
  if not found then raise exception 'affiliate not found'; end if;
end $$;

-- A provider who is not approved yet links themselves to an affiliate with the code. Same franchise only, never your own code, once.
create function public.use_referral_code(p_code text) returns void language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; aff affiliates%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  select * into v from vendors where id = caller;
  if me.id is null or v.id is null then raise exception 'only providers can use an affiliate code'; end if;
  select * into aff from affiliates where code = upper(trim(coalesce(p_code, ''))) and franchise_id = me.franchise_id and approved;
  if aff.id is null then raise exception 'code not found'; end if;
  if aff.id = caller then raise exception 'you cannot use your own code'; end if;
  if exists (select 1 from referrals where referred_user_id = caller) then raise exception 'you already used a code'; end if;
  if v.approved then raise exception 'codes can only be used before your shop is approved'; end if;
  insert into referrals (franchise_id, affiliate_id, referred_user_id) values (me.franchise_id, aff.id, caller);
end $$;

-- Called with the Master's rights when a referred provider pays a subscription (by hand now, by the payment webhook later).
-- Commission = payment x the affiliate's rate. One commission per payment source. Nothing happens for providers nobody referred.
create function public.record_commission(p_referred uuid, p_payment_minor integer, p_source text) returns uuid
language plpgsql security definer set search_path = public as $$
declare ref referrals%rowtype; aff affiliates%rowtype; amount integer; new_id uuid;
begin
  if not app.is_master() then raise exception 'only the master account can record commissions'; end if;
  if p_payment_minor is null or p_payment_minor <= 0 then raise exception 'invalid payment amount'; end if;
  if p_source is null or trim(p_source) = '' then raise exception 'a payment reference is required'; end if;
  select * into ref from referrals where referred_user_id = p_referred;
  if ref.id is null then return null; end if;
  select * into aff from affiliates where id = ref.affiliate_id;
  amount := floor(p_payment_minor::numeric * aff.commission_bps / 10000)::integer;
  if amount <= 0 then return null; end if;
  insert into affiliate_commissions (franchise_id, affiliate_id, referral_id, source, payment_minor, amount_minor)
  values (ref.franchise_id, ref.affiliate_id, ref.id, trim(p_source), p_payment_minor, amount)
  on conflict (source) do nothing returning id into new_id;
  return new_id;
end $$;

-- After the refund window the Master approves pending commissions, then records the payout once paid outside the app.
create function public.approve_commissions(p_affiliate uuid) returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  if not app.is_master() then raise exception 'only the master account can approve commissions'; end if;
  with moved as (
    update affiliate_commissions set status = 'approved', approved_at = now() where affiliate_id = p_affiliate and status = 'pending' returning amount_minor
  ) select coalesce(sum(amount_minor), 0)::integer into total from moved;
  return total;
end $$;

create function public.mark_commissions_paid(p_affiliate uuid) returns integer language plpgsql security definer set search_path = public as $$
declare total integer;
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  with moved as (
    update affiliate_commissions set status = 'paid', paid_at = now() where affiliate_id = p_affiliate and status = 'approved' returning amount_minor
  ) select coalesce(sum(amount_minor), 0)::integer into total from moved;
  return total;
end $$;

create function public.void_commission(p_commission uuid) returns void language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can void commissions'; end if;
  update affiliate_commissions set status = 'void' where id = p_commission and status in ('pending', 'approved');
  if not found then raise exception 'commission not found or already paid'; end if;
end $$;

-- ===== When an order is done: coins for both sides (rules set by the Master) =====
create function app.on_order_done() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'done' and old.status is distinct from 'done' then
    perform app.award(new.customer_id, 'order_done', 'customer');
    perform app.award(new.vendor_id, 'order_done', 'vendor');
  end if;
  return new;
end $$;
create trigger orders_done_rewards after update of status on orders for each row execute function app.on_order_done();

-- ===== Numbers for the dashboards =====
-- Master passes null (all franchises) or one franchise id; franchise staff must pass their own.
create function public.franchise_stats(p_franchise uuid)
returns table (vendors_total integer, vendors_pending integer, vendors_approved integer, vendors_online integer, customers integer,
               orders_30d integer, orders_done_30d integer, gross_done_30d_minor bigint)
language plpgsql stable security definer set search_path = public as $$
begin
  if not (app.is_master() or (p_franchise is not null and app.is_staff_of(p_franchise))) then raise exception 'not allowed'; end if;
  return query select
    (select count(*)::integer from vendors v where p_franchise is null or v.franchise_id = p_franchise),
    (select count(*)::integer from vendors v where v.approval_status = 'pending' and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.approved and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from vendors v where v.online and (p_franchise is null or v.franchise_id = p_franchise)),
    (select count(*)::integer from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select count(*)::integer from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise)),
    (select coalesce(sum(o.locked_price_minor + o.approved_extras_minor), 0)::bigint from orders o where o.status = 'done' and o.created_at >= now() - interval '30 days' and (p_franchise is null or o.franchise_id = p_franchise));
end $$;

revoke all on function public.set_user_role(uuid, app.user_role, uuid) from public, anon;
revoke all on function public.apply_affiliate() from public, anon;
revoke all on function public.approve_affiliate(uuid, integer) from public, anon;
revoke all on function public.use_referral_code(text) from public, anon;
revoke all on function public.record_commission(uuid, integer, text) from public, anon;
revoke all on function public.approve_commissions(uuid) from public, anon;
revoke all on function public.mark_commissions_paid(uuid) from public, anon;
revoke all on function public.void_commission(uuid) from public, anon;
revoke all on function public.franchise_stats(uuid) from public, anon;
grant execute on function public.set_user_role(uuid, app.user_role, uuid) to authenticated;
grant execute on function public.apply_affiliate() to authenticated;
grant execute on function public.approve_affiliate(uuid, integer) to authenticated;
grant execute on function public.use_referral_code(text) to authenticated;
grant execute on function public.record_commission(uuid, integer, text) to authenticated;
grant execute on function public.approve_commissions(uuid) to authenticated;
grant execute on function public.mark_commissions_paid(uuid) to authenticated;
grant execute on function public.void_commission(uuid) to authenticated;
grant execute on function public.franchise_stats(uuid) to authenticated;
