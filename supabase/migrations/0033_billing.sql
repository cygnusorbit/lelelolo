-- 0033: Stripe Billing for the Pro plan, part A (Phase 25A). Test mode first; billing stays OFF until the Master switches it on.
-- Our database stays the source of truth for who is Pro: a paid subscription only moves `vendors.pro_until` forward (never back), so a
-- later date set by hand (grant_pro) is never cut short by a payment. Stripe talks to us only through the stripe-webhook Edge Function,
-- which uses the service role; the functions it calls are closed to the apps. Nothing here stores a card or a Stripe secret.

-- ===== Settings: one row, read and written through functions only =====
create table billing_settings (
  singleton boolean primary key default true check (singleton),
  billing_on boolean not null default false,
  pro_price_minor integer check (pro_price_minor is null or pro_price_minor > 0),
  currency text not null default 'THB' check (currency ~ '^[A-Z]{3}$'),
  stripe_price_id text check (stripe_price_id is null or stripe_price_id ~ '^price_[A-Za-z0-9_]+$'),
  fee_plan_id uuid references fee_plans(id) on delete set null,
  updated_at timestamptz not null default now()
);
insert into billing_settings default values;

create table billing_customers (
  vendor_id uuid primary key references vendors(id) on delete cascade,
  stripe_customer_id text not null unique,
  created_at timestamptz not null default now()
);
create table billing_subscriptions (
  stripe_subscription_id text primary key,
  vendor_id uuid not null references vendors(id) on delete cascade,
  status text not null,
  current_period_end timestamptz,
  cancel_at_period_end boolean not null default false,
  event_at timestamptz not null,
  updated_at timestamptz not null default now()
);
create index billing_subscriptions_vendor on billing_subscriptions (vendor_id);
create table billing_invoices (
  stripe_invoice_id text primary key,
  vendor_id uuid not null references vendors(id) on delete cascade,
  amount_minor integer not null check (amount_minor >= 0),
  currency text not null,
  paid_at timestamptz not null default now()
);
-- Every Stripe event is handled once, even when Stripe sends it again.
create table billing_events (
  stripe_event_id text primary key,
  created_at timestamptz not null default now()
);
alter table billing_settings enable row level security;
alter table billing_customers enable row level security;
alter table billing_subscriptions enable row level security;
alter table billing_invoices enable row level security;
alter table billing_events enable row level security;
-- Hosted Supabase grants new tables to both roles by default.
revoke all on billing_settings, billing_customers, billing_subscriptions, billing_invoices, billing_events from anon, authenticated;

-- Is a status one where the provider has paid up (or is in the short grace period while Stripe retries the card)?
create function app.billing_paid_status(p_status text) returns boolean language sql immutable set search_path = public as $$
  select p_status in ('active', 'trialing', 'past_due')
$$;
revoke all on function app.billing_paid_status(text) from public, anon, authenticated;

-- ===== The Master's settings =====
create function public.get_billing_settings() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s billing_settings%rowtype;
begin
  if not app.is_master() then raise exception 'only the Master can see the billing settings'; end if;
  select * into s from billing_settings;
  return jsonb_build_object('billing_on', s.billing_on, 'pro_price_minor', s.pro_price_minor, 'currency', s.currency, 'stripe_price_id', s.stripe_price_id,
    'fee_plan_id', s.fee_plan_id, 'everyone_pro', (select everyone_pro from pro_settings),
    'active_subscribers', (select count(distinct vendor_id) from billing_subscriptions where app.billing_paid_status(status)));
end $$;
revoke all on function public.get_billing_settings() from public, anon;
grant execute on function public.get_billing_settings() to authenticated;

create function public.set_billing_settings(p_on boolean, p_price_minor integer, p_currency text, p_price_id text, p_fee_plan uuid) returns void
language plpgsql security definer set search_path = public as $$
declare v_currency text := upper(btrim(coalesce(p_currency, ''))); v_price text := nullif(btrim(coalesce(p_price_id, '')), '');
begin
  if not app.is_master() then raise exception 'only the Master can change the billing settings'; end if;
  if p_price_minor is not null and p_price_minor <= 0 then raise exception 'the price must be more than zero'; end if;
  if v_currency !~ '^[A-Z]{3}$' then raise exception 'the currency must be three capital letters, for example THB'; end if;
  if v_price is not null and v_price !~ '^price_[A-Za-z0-9_]+$' then raise exception 'the Stripe price id looks wrong (it starts with price_)'; end if;
  if p_fee_plan is not null and not exists (select 1 from fee_plans where id = p_fee_plan) then raise exception 'fee plan not found'; end if;
  if coalesce(p_on, false) then
    if p_price_minor is null or v_price is null then raise exception 'billing needs a price and a Stripe price id first'; end if;
    if (select everyone_pro from pro_settings) then raise exception 'turn off "Everyone has Pro" before switching billing on'; end if;
  end if;
  update billing_settings set billing_on = coalesce(p_on, false), pro_price_minor = p_price_minor, currency = v_currency, stripe_price_id = v_price,
    fee_plan_id = p_fee_plan, updated_at = now();
end $$;
revoke all on function public.set_billing_settings(boolean, integer, text, text, uuid) from public, anon;
grant execute on function public.set_billing_settings(boolean, integer, text, text, uuid) to authenticated;

-- ===== What a provider sees about their own plan =====
create function public.my_billing() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare uid uuid := auth.uid(); s billing_settings%rowtype; v vendors%rowtype; sub billing_subscriptions%rowtype;
begin
  if uid is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = uid;
  if v.id is null then raise exception 'only providers have a plan'; end if;
  select * into s from billing_settings;
  select * into sub from billing_subscriptions where vendor_id = uid order by (app.billing_paid_status(status)) desc, event_at desc limit 1;
  return jsonb_build_object(
    'can_buy', s.billing_on and s.stripe_price_id is not null and s.pro_price_minor is not null and not (select everyone_pro from pro_settings),
    'pro', app.is_pro(uid), 'everyone_pro', (select everyone_pro from pro_settings), 'pro_until', v.pro_until,
    'price_minor', case when s.billing_on then s.pro_price_minor end, 'currency', s.currency,
    'status', sub.status, 'cancel_at_period_end', coalesce(sub.cancel_at_period_end, false),
    'has_subscription', coalesce(app.billing_paid_status(sub.status), false));
end $$;
revoke all on function public.my_billing() from public, anon;
grant execute on function public.my_billing() to authenticated;

-- ===== Server-only: used by the Edge Functions with the service role =====
-- The Edge Function checks who is calling (their sign-in), then asks what to do for that person.
create function public.billing_checkout_info(p_vendor uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s billing_settings%rowtype;
begin
  select * into s from billing_settings;
  if not exists (select 1 from vendors where id = p_vendor) then return null; end if;
  return jsonb_build_object(
    'can_buy', s.billing_on and s.stripe_price_id is not null and s.pro_price_minor is not null and not (select everyone_pro from pro_settings),
    'price_id', s.stripe_price_id,
    'customer_id', (select stripe_customer_id from billing_customers where vendor_id = p_vendor),
    'has_subscription', exists (select 1 from billing_subscriptions where vendor_id = p_vendor and app.billing_paid_status(status)));
end $$;
revoke all on function public.billing_checkout_info(uuid) from public, anon, authenticated;

create function public.billing_set_customer(p_vendor uuid, p_customer text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if p_customer is null or p_customer !~ '^cus_[A-Za-z0-9_]+$' then raise exception 'invalid customer id'; end if;
  insert into billing_customers (vendor_id, stripe_customer_id) values (p_vendor, p_customer)
  on conflict (vendor_id) do update set stripe_customer_id = excluded.stripe_customer_id;
end $$;
revoke all on function public.billing_set_customer(uuid, text) from public, anon, authenticated;

-- A subscription changed. Returns {applied: true} the first time an event is seen, {applied: false, reason} otherwise.
create function public.billing_apply_subscription(p_event text, p_event_at timestamptz, p_sub text, p_customer text, p_vendor uuid, p_status text,
  p_period_end timestamptz, p_cancel boolean) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v uuid := p_vendor; old billing_subscriptions%rowtype; was_paid boolean; until_new timestamptz;
begin
  if p_event is null or p_sub is null or p_status is null or p_event_at is null then raise exception 'invalid subscription event'; end if;
  if p_period_end is not null and p_period_end > now() + interval '3 years' then raise exception 'the paid period is too far away'; end if;
  insert into billing_events (stripe_event_id) values (p_event) on conflict do nothing;
  if not found then return jsonb_build_object('applied', false, 'reason', 'already handled'); end if;
  if v is null then select vendor_id into v from billing_customers where stripe_customer_id = p_customer; end if;
  if v is null or not exists (select 1 from vendors where id = v) then return jsonb_build_object('applied', false, 'reason', 'unknown provider'); end if;
  if p_customer is not null and p_customer ~ '^cus_[A-Za-z0-9_]+$' then
    insert into billing_customers (vendor_id, stripe_customer_id) values (v, p_customer) on conflict (vendor_id) do nothing;
  end if;
  select * into old from billing_subscriptions where stripe_subscription_id = p_sub;
  -- Stripe can deliver events out of order: an older event never overwrites a newer one.
  if old.stripe_subscription_id is not null and old.event_at > p_event_at then return jsonb_build_object('applied', false, 'reason', 'older than the saved state'); end if;
  was_paid := coalesce(app.billing_paid_status(old.status), false);
  insert into billing_subscriptions (stripe_subscription_id, vendor_id, status, current_period_end, cancel_at_period_end, event_at)
  values (p_sub, v, p_status, p_period_end, coalesce(p_cancel, false), p_event_at)
  on conflict (stripe_subscription_id) do update set status = excluded.status, current_period_end = excluded.current_period_end,
    cancel_at_period_end = excluded.cancel_at_period_end, event_at = excluded.event_at, updated_at = now();
  if app.billing_paid_status(p_status) and p_period_end is not null then
    -- Only ever later: a date set by hand that is further away stays.
    update vendors set pro_until = greatest(coalesce(pro_until, p_period_end), p_period_end) where id = v returning pro_until into until_new;
    if not was_paid then
      perform app.queue_push(v, 'Pro is on', 'Thank you. Pro tools are open to you until ' || to_char(until_new at time zone 'UTC', 'YYYY-MM-DD') || '.',
        'เปิดใช้ Pro แล้ว', 'ขอบคุณ เครื่องมือ Pro เปิดให้ใช้จนถึง ' || to_char(until_new at time zone 'UTC', 'YYYY-MM-DD'), jsonb_build_object('kind', 'alerts'));
    end if;
  end if;
  return jsonb_build_object('applied', true, 'vendor', v);
end $$;
revoke all on function public.billing_apply_subscription(text, timestamptz, text, text, uuid, text, timestamptz, boolean) from public, anon, authenticated;

-- An invoice was paid or its payment failed. A paid invoice earns the affiliate commission (once per invoice).
create function public.billing_apply_invoice(p_event text, p_invoice text, p_customer text, p_amount_minor integer, p_currency text, p_paid boolean) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v uuid; ref referrals%rowtype; inserted text; fee uuid;
begin
  if p_event is null or p_invoice is null or p_amount_minor is null or p_amount_minor < 0 then raise exception 'invalid invoice event'; end if;
  insert into billing_events (stripe_event_id) values (p_event) on conflict do nothing;
  if not found then return jsonb_build_object('applied', false, 'reason', 'already handled'); end if;
  select vendor_id into v from billing_customers where stripe_customer_id = p_customer;
  if v is null then return jsonb_build_object('applied', false, 'reason', 'unknown provider'); end if;
  if p_paid then
    insert into billing_invoices (stripe_invoice_id, vendor_id, amount_minor, currency) values (p_invoice, v, p_amount_minor, upper(coalesce(p_currency, '')))
    on conflict do nothing returning stripe_invoice_id into inserted;
    if inserted is not null and p_amount_minor > 0 then
      select * into ref from referrals where referred_user_id = v;
      if ref.id is not null then
        select fee_plan_id into fee from billing_settings;
        perform app.add_commission(ref, p_amount_minor, 'stripe:' || p_invoice, fee);
      end if;
    end if;
  else
    perform app.queue_push(v, 'Your Pro payment did not go through', 'Please update your card in Plan and billing. Pro stays on until the end of the paid period.',
      'ชำระเงิน Pro ไม่สำเร็จ', 'โปรดอัปเดตบัตรใน แผนและการเรียกเก็บเงิน Pro ยังใช้ได้จนสิ้นสุดรอบที่ชำระแล้ว', jsonb_build_object('kind', 'alerts'));
  end if;
  return jsonb_build_object('applied', true, 'vendor', v);
end $$;
revoke all on function public.billing_apply_invoice(text, text, text, integer, text, boolean) from public, anon, authenticated;
