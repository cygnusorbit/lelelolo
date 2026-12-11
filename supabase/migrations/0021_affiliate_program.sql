-- Phase 16: the affiliate program (MASTER_PLAN Release 1.1 "Simple affiliate program").
-- Builds on 0007 (affiliates, referrals, affiliate_commissions). Everything the plan leaves to the Master is a setting here:
-- refund window, tax withheld, minimum payout, share link, and a commission rate and length (months) per fee plan.
-- New: franchisees can be referred too (the Master links them), commissions wait for the refund window and are then approved
-- automatically, monthly payout batches with tax withheld, payout details kept by each affiliate, a dashboard function for the
-- affiliate, a "which code did I use" function for providers, and a flag when one code brings in many sign-ups in a day.

-- ===== Settings (one row) =====
create table affiliate_settings (
  id boolean primary key default true check (id),
  refund_window_days integer not null default 14 check (refund_window_days between 0 and 90),
  withholding_bps integer not null default 0 check (withholding_bps between 0 and 3000),   -- tax withheld from payouts (300 = 3%)
  min_payout_minor integer not null default 0 check (min_payout_minor >= 0),            -- smaller balances wait for next month
  daily_signup_flag integer not null default 10 check (daily_signup_flag between 1 and 1000), -- more sign-ups with one code in a day raises a flag
  link_base_url text check (link_base_url is null or link_base_url ~ '^https://[^[:space:]/]+(/[^[:space:]]*)?$'),
  updated_at timestamptz not null default now()
);
insert into affiliate_settings default values;
alter table affiliate_settings enable row level security;
create policy affiliate_settings_read on affiliate_settings for select to authenticated using (true);
grant select on affiliate_settings to authenticated;
revoke insert, update, delete on affiliate_settings from authenticated;

create function public.set_affiliate_settings(p_refund_window_days integer, p_withholding_bps integer, p_min_payout_minor integer, p_link_base_url text, p_daily_signup_flag integer) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can change affiliate settings'; end if;
  update affiliate_settings set refund_window_days = p_refund_window_days, withholding_bps = p_withholding_bps, min_payout_minor = p_min_payout_minor,
    link_base_url = nullif(rtrim(btrim(coalesce(p_link_base_url, '')), '/'), ''), daily_signup_flag = p_daily_signup_flag, updated_at = now();
end $$;

-- ===== Commission per fee plan =====
create table affiliate_plan_rates (
  fee_plan_id uuid primary key references fee_plans(id) on delete cascade,
  commission_bps integer not null check (commission_bps between 0 and 2000),
  months integer check (months is null or months between 1 and 120),   -- null = for as long as the referred account pays
  updated_at timestamptz not null default now()
);
alter table affiliate_plan_rates enable row level security;
create policy affiliate_plan_rates_read on affiliate_plan_rates for select to authenticated using (true);
create policy affiliate_plan_rates_master on affiliate_plan_rates for all to authenticated using (app.is_master()) with check (app.is_master());
grant select, insert, update, delete on affiliate_plan_rates to authenticated;

-- ===== Referred franchisees =====
alter table referrals alter column referred_user_id drop not null;
alter table referrals add column referred_franchise_id uuid unique references franchises(id) on delete cascade;
alter table referrals add constraint referrals_one_target check ((referred_user_id is null) <> (referred_franchise_id is null));

-- ===== Commissions learn their plan, their approval time and their payout =====
create table affiliate_payouts (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  affiliate_id uuid not null references affiliates(id),
  period text not null check (period ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  gross_minor integer not null check (gross_minor > 0),
  withholding_bps integer not null check (withholding_bps between 0 and 3000),
  withholding_minor integer not null check (withholding_minor >= 0),
  net_minor integer not null check (net_minor >= 0),
  status text not null default 'due' check (status in ('due', 'paid')),
  reference text check (reference is null or char_length(reference) between 1 and 80),
  created_at timestamptz not null default now(),
  created_by uuid references profiles(id) on delete set null,
  paid_at timestamptz,
  unique (affiliate_id, period),
  check (gross_minor = withholding_minor + net_minor)
);
alter table affiliate_payouts enable row level security;
create policy affiliate_payouts_read on affiliate_payouts for select to authenticated using (affiliate_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
grant select on affiliate_payouts to authenticated;

alter table affiliate_commissions add column fee_plan_id uuid references fee_plans(id) on delete set null;
alter table affiliate_commissions add column rate_bps integer check (rate_bps is null or rate_bps between 0 and 2000);
alter table affiliate_commissions add column approve_after timestamptz;
alter table affiliate_commissions add column payout_id uuid references affiliate_payouts(id) on delete set null;
update affiliate_commissions set approve_after = created_at where approve_after is null;

-- ===== Payout details (kept by the affiliate, read by the Master to pay) =====
create table affiliate_payout_details (
  affiliate_id uuid primary key references affiliates(id) on delete cascade,
  method text not null check (method in ('promptpay', 'bank')),
  account_name text not null check (char_length(btrim(account_name)) between 2 and 100),
  account_number text not null check (account_number ~ '^[0-9-]{9,30}$'),
  bank_name text check (bank_name is null or char_length(btrim(bank_name)) between 2 and 60),
  tax_id text check (tax_id is null or tax_id ~ '^[0-9]{13}$'),          -- Thai 13-digit ID, for the withholding certificate
  updated_at timestamptz not null default now(),
  check (method = 'promptpay' or bank_name is not null)
);
alter table affiliate_payout_details enable row level security;
create policy affiliate_payout_details_read on affiliate_payout_details for select to authenticated using (affiliate_id = auth.uid() or app.is_master());
grant select on affiliate_payout_details to authenticated;

create function public.set_my_payout_details(p_method text, p_account_name text, p_account_number text, p_bank_name text, p_tax_id text) returns void
language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid();
begin
  if me is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from affiliates where id = me) then raise exception 'affiliate not found'; end if;
  insert into affiliate_payout_details (affiliate_id, method, account_name, account_number, bank_name, tax_id)
  values (me, p_method, btrim(p_account_name), regexp_replace(btrim(p_account_number), '[[:space:]]', '', 'g'),
          nullif(btrim(coalesce(p_bank_name, '')), ''), nullif(regexp_replace(coalesce(p_tax_id, ''), '[^0-9]', '', 'g'), ''))
  on conflict (affiliate_id) do update set method = excluded.method, account_name = excluded.account_name, account_number = excluded.account_number,
    bank_name = excluded.bank_name, tax_id = excluded.tax_id, updated_at = now();
end $$;

-- ===== Fraud flags =====
create table affiliate_flags (
  id uuid primary key default gen_random_uuid(),
  affiliate_id uuid not null references affiliates(id) on delete cascade,
  reason text not null check (reason in ('many_signups', 'manual')),
  detail text,
  created_at timestamptz not null default now(),
  resolved_at timestamptz,
  resolved_by uuid references profiles(id) on delete set null
);
alter table affiliate_flags enable row level security;
create policy affiliate_flags_read on affiliate_flags for select to authenticated using (app.is_master());
grant select on affiliate_flags to authenticated;

create function public.resolve_affiliate_flag(p_flag uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can settle flags'; end if;
  update affiliate_flags set resolved_at = now(), resolved_by = auth.uid() where id = p_flag and resolved_at is null;
  if not found then raise exception 'flag not found'; end if;
end $$;

-- use_referral_code, as in 0007, plus the daily sign-up flag.
create or replace function public.use_referral_code(p_code text) returns void language plpgsql security definer set search_path = public as $$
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
  -- Sign-ups above the Master's daily number still count; the Master decides after looking at the flag.
  if (select count(*) from referrals where affiliate_id = aff.id and created_at >= date_trunc('day', now())) > (select daily_signup_flag from affiliate_settings)
     and not exists (select 1 from affiliate_flags where affiliate_id = aff.id and reason = 'many_signups' and created_at >= date_trunc('day', now())) then
    insert into affiliate_flags (affiliate_id, reason, detail) values (aff.id, 'many_signups', 'more than ' || (select daily_signup_flag from affiliate_settings) || ' sign-ups today');
  end if;
end $$;

-- Master: a new franchisee came through an affiliate's code (any franchise's affiliate). Once per franchise; staff of that franchise cannot refer it.
create function public.link_franchise_referral(p_franchise uuid, p_code text) returns void
language plpgsql security definer set search_path = public as $$
declare aff affiliates%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can link a franchise'; end if;
  if not exists (select 1 from franchises where id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  select * into aff from affiliates where code = upper(trim(coalesce(p_code, ''))) and approved;
  if aff.id is null then raise exception 'code not found'; end if;
  if exists (select 1 from profiles where id = aff.id and role = 'franchise' and franchise_id = p_franchise) then raise exception 'you cannot use your own code'; end if;
  if exists (select 1 from referrals where referred_franchise_id = p_franchise) then raise exception 'this franchise already has a referral'; end if;
  insert into referrals (franchise_id, affiliate_id, referred_franchise_id) values (aff.franchise_id, aff.id, p_franchise);
end $$;

-- ===== Recording commission =====
-- Commission = payment x rate. With a fee plan that has an affiliate rate, that rate and its length (months since the referral) apply;
-- otherwise the affiliate's own rate (0007). It waits for the refund window before it is approved. Once per payment reference.
create function app.add_commission(ref referrals, p_payment_minor integer, p_source text, p_fee_plan uuid) returns uuid
language plpgsql security definer set search_path = public as $$
declare aff affiliates%rowtype; pr affiliate_plan_rates%rowtype; v_bps integer; v_amount integer; v_window integer; new_id uuid;
begin
  if p_payment_minor is null or p_payment_minor <= 0 then raise exception 'invalid payment amount'; end if;
  if p_source is null or btrim(p_source) = '' then raise exception 'a payment reference is required'; end if;
  select * into aff from affiliates where id = ref.affiliate_id;
  if p_fee_plan is not null then select * into pr from affiliate_plan_rates where fee_plan_id = p_fee_plan; end if;
  if pr.fee_plan_id is not null then
    if pr.months is not null and now() >= ref.created_at + make_interval(months => pr.months) then return null; end if;
    v_bps := pr.commission_bps;
  else
    v_bps := aff.commission_bps;
  end if;
  v_amount := floor(p_payment_minor::numeric * v_bps / 10000)::integer;
  if v_amount <= 0 then return null; end if;
  select refund_window_days into v_window from affiliate_settings;
  insert into affiliate_commissions (franchise_id, affiliate_id, referral_id, source, payment_minor, amount_minor, fee_plan_id, rate_bps, approve_after)
  values (ref.franchise_id, ref.affiliate_id, ref.id, btrim(p_source), p_payment_minor, v_amount, p_fee_plan, v_bps, now() + make_interval(days => coalesce(v_window, 0)))
  on conflict (source) do nothing returning id into new_id;
  return new_id;
end $$;
revoke all on function app.add_commission(referrals, integer, text, uuid) from public, anon, authenticated;

-- Same name and first three arguments as 0007, plus an optional fee plan.
drop function public.record_commission(uuid, integer, text);
create function public.record_commission(p_referred uuid, p_payment_minor integer, p_source text, p_fee_plan uuid default null) returns uuid
language plpgsql security definer set search_path = public as $$
declare ref referrals%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can record commissions'; end if;
  if p_payment_minor is null or p_payment_minor <= 0 then raise exception 'invalid payment amount'; end if;
  if p_source is null or btrim(p_source) = '' then raise exception 'a payment reference is required'; end if;
  select * into ref from referrals where referred_user_id = p_referred;
  if ref.id is null then return null; end if;
  return app.add_commission(ref, p_payment_minor, p_source, p_fee_plan);
end $$;

create function public.record_franchise_commission(p_franchise uuid, p_payment_minor integer, p_source text, p_fee_plan uuid default null) returns uuid
language plpgsql security definer set search_path = public as $$
declare ref referrals%rowtype;
begin
  if not app.is_master() then raise exception 'only the master account can record commissions'; end if;
  if p_payment_minor is null or p_payment_minor <= 0 then raise exception 'invalid payment amount'; end if;
  if p_source is null or btrim(p_source) = '' then raise exception 'a payment reference is required'; end if;
  select * into ref from referrals where referred_franchise_id = p_franchise;
  if ref.id is null then return null; end if;
  return app.add_commission(ref, p_payment_minor, p_source, p_fee_plan);
end $$;

-- Pending commissions whose refund window has passed become approved. Runs whenever the Master or the affiliate looks.
create function app.approve_due_commissions(p_affiliate uuid) returns void
language sql security definer set search_path = public as $$
  update affiliate_commissions set status = 'approved', approved_at = now()
  where status = 'pending' and approve_after <= now() and (p_affiliate is null or affiliate_id = p_affiliate)
$$;
revoke all on function app.approve_due_commissions(uuid) from public, anon, authenticated;

-- ===== Monthly payouts =====
-- Master: one payout per affiliate for the month, from every approved commission not yet in a payout, when it reaches the minimum.
-- Tax withheld at the current setting. Returns how many payouts were made.
create function public.create_affiliate_payouts(p_period text) returns integer
language plpgsql security definer set search_path = public as $$
declare s affiliate_settings%rowtype; a record; n integer := 0; pid uuid; wh integer;
begin
  if not app.is_master() then raise exception 'only the master account can make payouts'; end if;
  if p_period is null or p_period !~ '^[0-9]{4}-(0[1-9]|1[0-2])$' then raise exception 'the month must look like 2026-12'; end if;
  perform app.approve_due_commissions(null);
  select * into s from affiliate_settings;
  for a in
    select c.affiliate_id, f.franchise_id, sum(c.amount_minor)::integer as gross
    from affiliate_commissions c join affiliates f on f.id = c.affiliate_id
    where c.status = 'approved' and c.payout_id is null
    group by c.affiliate_id, f.franchise_id
    having sum(c.amount_minor) > 0 and sum(c.amount_minor) >= s.min_payout_minor
  loop
    if exists (select 1 from affiliate_payouts where affiliate_id = a.affiliate_id and period = p_period) then continue; end if;
    wh := floor(a.gross::numeric * s.withholding_bps / 10000)::integer;
    insert into affiliate_payouts (franchise_id, affiliate_id, period, gross_minor, withholding_bps, withholding_minor, net_minor, created_by)
    values (a.franchise_id, a.affiliate_id, p_period, a.gross, s.withholding_bps, wh, a.gross - wh, auth.uid()) returning id into pid;
    update affiliate_commissions set payout_id = pid where affiliate_id = a.affiliate_id and status = 'approved' and payout_id is null;
    n := n + 1;
  end loop;
  return n;
end $$;

-- Master: the payout was transferred outside the app; its commissions become paid.
create function public.mark_affiliate_payout_paid(p_payout uuid, p_reference text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the master account can record payouts'; end if;
  if p_reference is null or btrim(p_reference) = '' then raise exception 'a payment reference is required'; end if;
  update affiliate_payouts set status = 'paid', paid_at = now(), reference = left(btrim(p_reference), 80) where id = p_payout and status = 'due';
  if not found then raise exception 'payout not found or already paid'; end if;
  update affiliate_commissions set status = 'paid', paid_at = now() where payout_id = p_payout and status = 'approved';
end $$;

-- 0007's "mark everything approved as paid" would skip the payout batch and its tax record: from now on payouts go through batches.
drop function public.mark_commissions_paid(uuid);

-- ===== What the affiliate and the referred provider see =====
create function public.my_affiliate() returns jsonb
language plpgsql security definer set search_path = public as $$
declare me uuid := auth.uid(); a affiliates%rowtype; s affiliate_settings%rowtype; d affiliate_payout_details%rowtype;
begin
  if me is null then raise exception 'sign in first'; end if;
  select * into a from affiliates where id = me;
  if a.id is null then return jsonb_build_object('status', 'none'); end if;
  perform app.approve_due_commissions(me);
  select * into s from affiliate_settings;
  select * into d from affiliate_payout_details where affiliate_id = me;
  return jsonb_build_object(
    'status', case when a.approved then 'approved' else 'waiting' end,
    'code', a.code,
    'link', case when s.link_base_url is not null then s.link_base_url || '/a/' || a.code end,
    'own_rate_bps', a.commission_bps,
    'providers', (select count(*) from referrals where affiliate_id = me and referred_user_id is not null),
    'franchises', (select count(*) from referrals where affiliate_id = me and referred_franchise_id is not null),
    'pending_minor', coalesce((select sum(amount_minor) from affiliate_commissions where affiliate_id = me and status = 'pending'), 0),
    'approved_minor', coalesce((select sum(amount_minor) from affiliate_commissions where affiliate_id = me and status = 'approved'), 0),
    'paid_minor', coalesce((select sum(amount_minor) from affiliate_commissions where affiliate_id = me and status = 'paid'), 0),
    'refund_window_days', s.refund_window_days,
    'has_payout_details', d.affiliate_id is not null,
    'payout_method', d.method,
    'payouts', coalesce((select jsonb_agg(jsonb_build_object('period', p.period, 'gross_minor', p.gross_minor, 'withholding_minor', p.withholding_minor, 'net_minor', p.net_minor, 'status', p.status, 'paid_at', p.paid_at) order by p.period desc)
                         from affiliate_payouts p where p.affiliate_id = me), '[]'::jsonb));
end $$;

-- The code this provider signed up with (null when none), so the app knows whether to offer "Enter a code".
create function public.my_referral_code() returns text
language sql stable security definer set search_path = public as $$
  select a.code from referrals r join affiliates a on a.id = r.affiliate_id where r.referred_user_id = auth.uid()
$$;

-- Public landing page: is this a working code? Only says yes or no (no name, no numbers).
create function public.affiliate_code_ok(p_code text) returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from affiliates where code = upper(btrim(coalesce(p_code, ''))) and approved)
$$;

-- ===== Access =====
revoke all on function public.set_affiliate_settings(integer, integer, integer, text, integer) from public, anon;
revoke all on function public.set_my_payout_details(text, text, text, text, text) from public, anon;
revoke all on function public.resolve_affiliate_flag(uuid) from public, anon;
revoke all on function public.link_franchise_referral(uuid, text) from public, anon;
revoke all on function public.record_commission(uuid, integer, text, uuid) from public, anon;
revoke all on function public.record_franchise_commission(uuid, integer, text, uuid) from public, anon;
revoke all on function public.create_affiliate_payouts(text) from public, anon;
revoke all on function public.mark_affiliate_payout_paid(uuid, text) from public, anon;
revoke all on function public.my_affiliate() from public, anon;
revoke all on function public.my_referral_code() from public, anon;
revoke all on function public.affiliate_code_ok(text) from public;
grant execute on function public.set_affiliate_settings(integer, integer, integer, text, integer) to authenticated;
grant execute on function public.set_my_payout_details(text, text, text, text, text) to authenticated;
grant execute on function public.resolve_affiliate_flag(uuid) to authenticated;
grant execute on function public.link_franchise_referral(uuid, text) to authenticated;
grant execute on function public.record_commission(uuid, integer, text, uuid) to authenticated;
grant execute on function public.record_franchise_commission(uuid, integer, text, uuid) to authenticated;
grant execute on function public.create_affiliate_payouts(text) to authenticated;
grant execute on function public.mark_affiliate_payout_paid(uuid, text) to authenticated;
grant execute on function public.my_affiliate() to authenticated;
grant execute on function public.my_referral_code() to authenticated;
grant execute on function public.affiliate_code_ok(text) to anon, authenticated;
