-- 0034: Stripe Billing, part B (Phase 25B). Still test mode first, and billing stays OFF until the Master switches it on (0033).
-- Adds: monthly prices for the franchise Standard and White-label plans and a franchise subscription record (status and paid-until only: paying never
-- locks a franchise or changes its plan by itself), a list of failed payments ("dunning": Stripe retries the card, people get a notice, the Master sees
-- what is still unpaid), refunds the Master can issue (recorded here, and the matching affiliate commission is voided when the payment is fully refunded),
-- and the Master's billing report. As in 0033, Stripe reaches us only through the Edge Functions with the service role; those functions are closed to the apps.

-- ===== Franchise prices (same currency as the Pro price) =====
alter table billing_settings
  add column std_price_minor integer check (std_price_minor is null or std_price_minor > 0),
  add column std_price_id text check (std_price_id is null or std_price_id ~ '^price_[A-Za-z0-9_]+$'),
  add column wl_price_minor integer check (wl_price_minor is null or wl_price_minor > 0),
  add column wl_price_id text check (wl_price_id is null or wl_price_id ~ '^price_[A-Za-z0-9_]+$');

-- ===== Franchise subscriptions =====
create table billing_franchise_customers (
  franchise_id uuid primary key references franchises(id) on delete cascade,
  stripe_customer_id text not null unique,
  created_at timestamptz not null default now()
);
create table billing_franchise_subscriptions (
  stripe_subscription_id text primary key,
  franchise_id uuid not null references franchises(id) on delete cascade,
  status text not null,
  current_period_end timestamptz,
  cancel_at_period_end boolean not null default false,
  event_at timestamptz not null,
  updated_at timestamptz not null default now()
);
create index billing_franchise_subscriptions_franchise on billing_franchise_subscriptions (franchise_id);

-- ===== An invoice can now belong to a franchise, remembers its payment and how much was refunded =====
alter table billing_invoices alter column vendor_id drop not null;
alter table billing_invoices
  add column franchise_id uuid references franchises(id) on delete cascade,
  add column payment_intent text,
  add column refunded_minor integer not null default 0 check (refunded_minor >= 0),
  add column refunded_at timestamptz,
  add column refunded_by uuid;
alter table billing_invoices add constraint billing_invoices_one_payer check (num_nonnulls(vendor_id, franchise_id) = 1);
alter table billing_invoices add constraint billing_invoices_refund_within_payment check (refunded_minor <= amount_minor);
create index billing_invoices_payment_intent on billing_invoices (payment_intent);

-- ===== Failed payments: one row per invoice, with how many tries failed so far; closed when the invoice is paid =====
create table billing_failures (
  stripe_invoice_id text primary key,
  vendor_id uuid references vendors(id) on delete cascade,
  franchise_id uuid references franchises(id) on delete cascade,
  amount_minor integer not null check (amount_minor >= 0),
  currency text not null,
  attempts integer not null default 1 check (attempts >= 1),
  last_failed_at timestamptz not null default now(),
  resolved_at timestamptz,
  check (num_nonnulls(vendor_id, franchise_id) = 1)
);
create index billing_failures_open on billing_failures (last_failed_at desc) where resolved_at is null;

alter table billing_franchise_customers enable row level security;
alter table billing_franchise_subscriptions enable row level security;
alter table billing_failures enable row level security;
revoke all on billing_franchise_customers, billing_franchise_subscriptions, billing_failures from anon, authenticated;

-- ===== The Master's settings now include the franchise prices =====
create or replace function public.get_billing_settings() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s billing_settings%rowtype;
begin
  if not app.is_master() then raise exception 'only the Master can see the billing settings'; end if;
  select * into s from billing_settings;
  return jsonb_build_object('billing_on', s.billing_on, 'pro_price_minor', s.pro_price_minor, 'currency', s.currency, 'stripe_price_id', s.stripe_price_id,
    'fee_plan_id', s.fee_plan_id, 'everyone_pro', (select everyone_pro from pro_settings),
    'active_subscribers', (select count(distinct vendor_id) from billing_subscriptions where app.billing_paid_status(status)),
    'std_price_minor', s.std_price_minor, 'std_price_id', s.std_price_id, 'wl_price_minor', s.wl_price_minor, 'wl_price_id', s.wl_price_id,
    'franchise_subscribers', (select count(distinct franchise_id) from billing_franchise_subscriptions where app.billing_paid_status(status)));
end $$;

create function public.set_franchise_prices(p_std_minor integer, p_std_id text, p_wl_minor integer, p_wl_id text) returns void
language plpgsql security definer set search_path = public as $$
declare v_std text := nullif(btrim(coalesce(p_std_id, '')), ''); v_wl text := nullif(btrim(coalesce(p_wl_id, '')), '');
begin
  if not app.is_master() then raise exception 'only the Master can change the billing settings'; end if;
  if (p_std_minor is not null and p_std_minor <= 0) or (p_wl_minor is not null and p_wl_minor <= 0) then raise exception 'the price must be more than zero'; end if;
  if (v_std is not null and v_std !~ '^price_[A-Za-z0-9_]+$') or (v_wl is not null and v_wl !~ '^price_[A-Za-z0-9_]+$') then
    raise exception 'the Stripe price id looks wrong (it starts with price_)';
  end if;
  update billing_settings set std_price_minor = p_std_minor, std_price_id = v_std, wl_price_minor = p_wl_minor, wl_price_id = v_wl, updated_at = now();
end $$;
revoke all on function public.set_franchise_prices(integer, text, integer, text) from public, anon;
grant execute on function public.set_franchise_prices(integer, text, integer, text) to authenticated;

-- ===== What franchise staff see about their franchise's plan =====
create function public.my_franchise_billing() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare fid uuid := app.my_franchise(); f franchises%rowtype; s billing_settings%rowtype; sub billing_franchise_subscriptions%rowtype;
  v_price integer; v_price_id text;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if fid is null or not app.is_staff_of(fid) then raise exception 'only franchise staff have a franchise plan'; end if;
  select * into f from franchises where id = fid;
  select * into s from billing_settings;
  v_price := case when f.plan = 'white_label' then s.wl_price_minor else s.std_price_minor end;
  v_price_id := case when f.plan = 'white_label' then s.wl_price_id else s.std_price_id end;
  select * into sub from billing_franchise_subscriptions where franchise_id = fid order by (app.billing_paid_status(status)) desc, event_at desc limit 1;
  return jsonb_build_object(
    'plan', f.plan, 'franchise', f.name,
    'can_buy', s.billing_on and v_price is not null and v_price_id is not null and not coalesce(app.billing_paid_status(sub.status), false),
    'price_minor', case when s.billing_on then v_price end, 'currency', s.currency,
    'status', sub.status, 'cancel_at_period_end', coalesce(sub.cancel_at_period_end, false),
    'paid_until', case when app.billing_paid_status(sub.status) then sub.current_period_end end,
    'has_subscription', coalesce(app.billing_paid_status(sub.status), false));
end $$;
revoke all on function public.my_franchise_billing() from public, anon;
grant execute on function public.my_franchise_billing() to authenticated;

-- ===== Server-only (service role): franchise checkout =====
create function public.billing_franchise_checkout_info(p_user uuid) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare p profiles%rowtype; f franchises%rowtype; s billing_settings%rowtype; v_price integer; v_price_id text;
begin
  select * into p from profiles where id = p_user;
  if p.id is null or p.role <> 'franchise' or p.franchise_id is null then return null; end if;
  select * into f from franchises where id = p.franchise_id;
  select * into s from billing_settings;
  v_price := case when f.plan = 'white_label' then s.wl_price_minor else s.std_price_minor end;
  v_price_id := case when f.plan = 'white_label' then s.wl_price_id else s.std_price_id end;
  return jsonb_build_object(
    'franchise_id', f.id,
    'can_buy', s.billing_on and v_price is not null and v_price_id is not null,
    'price_id', v_price_id,
    'customer_id', (select stripe_customer_id from billing_franchise_customers where franchise_id = f.id),
    'has_subscription', exists (select 1 from billing_franchise_subscriptions where franchise_id = f.id and app.billing_paid_status(status)));
end $$;
revoke all on function public.billing_franchise_checkout_info(uuid) from public, anon, authenticated;

create function public.billing_set_franchise_customer(p_franchise uuid, p_customer text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if p_customer is null or p_customer !~ '^cus_[A-Za-z0-9_]+$' then raise exception 'invalid customer id'; end if;
  insert into billing_franchise_customers (franchise_id, stripe_customer_id) values (p_franchise, p_customer)
  on conflict (franchise_id) do update set stripe_customer_id = excluded.stripe_customer_id;
end $$;
revoke all on function public.billing_set_franchise_customer(uuid, text) from public, anon, authenticated;

-- A franchise subscription changed. Same rules as for providers (once per event, never older than the saved state), but only status and
-- paid-until are recorded: the franchise plan itself is still changed by the Master.
create function public.billing_apply_franchise_subscription(p_event text, p_event_at timestamptz, p_sub text, p_customer text, p_franchise uuid, p_status text,
  p_period_end timestamptz, p_cancel boolean) returns jsonb
language plpgsql security definer set search_path = public as $$
declare f uuid := p_franchise; old billing_franchise_subscriptions%rowtype; was_paid boolean; staff uuid;
begin
  if p_event is null or p_sub is null or p_status is null or p_event_at is null then raise exception 'invalid subscription event'; end if;
  if p_period_end is not null and p_period_end > now() + interval '3 years' then raise exception 'the paid period is too far away'; end if;
  insert into billing_events (stripe_event_id) values (p_event) on conflict do nothing;
  if not found then return jsonb_build_object('applied', false, 'reason', 'already handled'); end if;
  if f is null then select franchise_id into f from billing_franchise_customers where stripe_customer_id = p_customer; end if;
  if f is null or not exists (select 1 from franchises where id = f) then return jsonb_build_object('applied', false, 'reason', 'unknown franchise'); end if;
  if p_customer is not null and p_customer ~ '^cus_[A-Za-z0-9_]+$' then
    insert into billing_franchise_customers (franchise_id, stripe_customer_id) values (f, p_customer) on conflict (franchise_id) do nothing;
  end if;
  select * into old from billing_franchise_subscriptions where stripe_subscription_id = p_sub;
  if old.stripe_subscription_id is not null and old.event_at > p_event_at then return jsonb_build_object('applied', false, 'reason', 'older than the saved state'); end if;
  was_paid := coalesce(app.billing_paid_status(old.status), false);
  insert into billing_franchise_subscriptions (stripe_subscription_id, franchise_id, status, current_period_end, cancel_at_period_end, event_at)
  values (p_sub, f, p_status, p_period_end, coalesce(p_cancel, false), p_event_at)
  on conflict (stripe_subscription_id) do update set status = excluded.status, current_period_end = excluded.current_period_end,
    cancel_at_period_end = excluded.cancel_at_period_end, event_at = excluded.event_at, updated_at = now();
  if app.billing_paid_status(p_status) and not was_paid then
    for staff in select id from profiles where role = 'franchise' and franchise_id = f loop
      perform app.queue_push(staff, 'Your franchise plan is on', 'Thank you. Your franchise plan is paid.',
        'เปิดใช้แผนแฟรนไชส์แล้ว', 'ขอบคุณ ชำระค่าแผนแฟรนไชส์เรียบร้อย', jsonb_build_object('kind', 'alerts'));
    end loop;
  end if;
  return jsonb_build_object('applied', true, 'franchise', f);
end $$;
revoke all on function public.billing_apply_franchise_subscription(text, timestamptz, text, text, uuid, text, timestamptz, boolean) from public, anon, authenticated;

-- ===== Invoices: now for providers and franchises, with the payment, failures that close when paid, and the commission =====
drop function public.billing_apply_invoice(text, text, text, integer, text, boolean);
create function public.billing_apply_invoice(p_event text, p_invoice text, p_customer text, p_amount_minor integer, p_currency text, p_paid boolean,
  p_payment_intent text default null) returns jsonb
language plpgsql security definer set search_path = public as $$
declare v uuid; f uuid; ref referrals%rowtype; inserted text; fee uuid; staff uuid; cur text := upper(coalesce(p_currency, '')); tries integer;
begin
  if p_event is null or p_invoice is null or p_amount_minor is null or p_amount_minor < 0 then raise exception 'invalid invoice event'; end if;
  insert into billing_events (stripe_event_id) values (p_event) on conflict do nothing;
  if not found then return jsonb_build_object('applied', false, 'reason', 'already handled'); end if;
  select vendor_id into v from billing_customers where stripe_customer_id = p_customer;
  if v is null then select franchise_id into f from billing_franchise_customers where stripe_customer_id = p_customer; end if;
  if v is null and f is null then return jsonb_build_object('applied', false, 'reason', 'unknown provider'); end if;
  if p_paid then
    insert into billing_invoices (stripe_invoice_id, vendor_id, franchise_id, amount_minor, currency, payment_intent)
    values (p_invoice, v, f, p_amount_minor, cur, p_payment_intent)
    on conflict do nothing returning stripe_invoice_id into inserted;
    update billing_failures set resolved_at = now() where stripe_invoice_id = p_invoice and resolved_at is null;
    if inserted is not null and p_amount_minor > 0 then
      select * into ref from referrals where (v is not null and referred_user_id = v) or (f is not null and referred_franchise_id = f) limit 1;
      if ref.id is not null then
        select fee_plan_id into fee from billing_settings;
        perform app.add_commission(ref, p_amount_minor, 'stripe:' || p_invoice, fee);
      end if;
    end if;
  else
    insert into billing_failures (stripe_invoice_id, vendor_id, franchise_id, amount_minor, currency)
    values (p_invoice, v, f, p_amount_minor, cur)
    on conflict (stripe_invoice_id) do update set attempts = billing_failures.attempts + 1, last_failed_at = now(), resolved_at = null,
      amount_minor = excluded.amount_minor
    returning attempts into tries;
    if v is not null then
      perform app.queue_push(v, 'Your Pro payment did not go through', 'Please update your card in Plan and billing. Pro stays on until the end of the paid period.',
        'ชำระเงิน Pro ไม่สำเร็จ', 'โปรดอัปเดตบัตรใน แผนและการเรียกเก็บเงิน Pro ยังใช้ได้จนสิ้นรอบที่ชำระแล้ว', jsonb_build_object('kind', 'alerts'));
    else
      for staff in select id from profiles where role = 'franchise' and franchise_id = f loop
        perform app.queue_push(staff, 'Your franchise plan payment did not go through', 'Please update your card in Plan and billing.',
          'ชำระค่าแผนแฟรนไชส์ไม่สำเร็จ', 'โปรดอัปเดตบัตรใน แผนและการเรียกเก็บเงิน', jsonb_build_object('kind', 'alerts'));
      end loop;
    end if;
  end if;
  return jsonb_build_object('applied', true, 'vendor', v, 'franchise', f, 'attempts', tries);
end $$;
revoke all on function public.billing_apply_invoice(text, text, text, integer, text, boolean, text) from public, anon, authenticated;

-- ===== Refunds =====
-- What the Master's refund needs to know (the Edge Function asks, with the caller's id, before it talks to Stripe).
create function public.billing_refund_info(p_user uuid, p_invoice text) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare inv billing_invoices%rowtype;
begin
  if not coalesce((select role = 'master' from profiles where id = p_user), false) then return jsonb_build_object('is_master', false); end if;
  select * into inv from billing_invoices where stripe_invoice_id = p_invoice;
  if inv.stripe_invoice_id is null then return jsonb_build_object('is_master', true, 'found', false); end if;
  return jsonb_build_object('is_master', true, 'found', true, 'payment_intent', inv.payment_intent, 'amount_minor', inv.amount_minor,
    'refunded_minor', inv.refunded_minor, 'currency', lower(inv.currency));
end $$;
revoke all on function public.billing_refund_info(uuid, text) from public, anon, authenticated;

-- A payment was refunded, in whole or in part. p_total is the TOTAL refunded so far for that payment, so hearing about the same refund twice
-- (our own refund and Stripe's event) changes nothing. When the payment is fully refunded, the affiliate commission for it is voided unless
-- it was already paid out (then it is reported, not clawed back). A refund never changes Pro dates: use grant_pro for that.
create function public.billing_apply_refund(p_event text, p_invoice text, p_payment_intent text, p_total integer, p_by uuid default null) returns jsonb
language plpgsql security definer set search_path = public as $$
declare inv billing_invoices%rowtype; voided integer := 0; commission_paid boolean := false;
begin
  if p_event is null or p_total is null or p_total < 0 then raise exception 'invalid refund event'; end if;
  insert into billing_events (stripe_event_id) values (p_event) on conflict do nothing;
  if not found then return jsonb_build_object('applied', false, 'reason', 'already handled'); end if;
  select * into inv from billing_invoices
  where (p_invoice is not null and stripe_invoice_id = p_invoice) or (p_invoice is null and p_payment_intent is not null and payment_intent = p_payment_intent)
  limit 1;
  if inv.stripe_invoice_id is null then return jsonb_build_object('applied', false, 'reason', 'unknown invoice'); end if;
  if p_total > inv.amount_minor then raise exception 'refund is more than the payment'; end if;
  if p_total > inv.refunded_minor then
    update billing_invoices set refunded_minor = p_total, refunded_at = now(), refunded_by = coalesce(p_by, refunded_by) where stripe_invoice_id = inv.stripe_invoice_id;
  end if;
  if p_total >= inv.amount_minor and inv.amount_minor > 0 then
    update affiliate_commissions set status = 'void' where source = 'stripe:' || inv.stripe_invoice_id and status in ('pending', 'approved');
    get diagnostics voided = row_count;
    commission_paid := exists (select 1 from affiliate_commissions where source = 'stripe:' || inv.stripe_invoice_id and status = 'paid');
  end if;
  return jsonb_build_object('applied', true, 'invoice', inv.stripe_invoice_id, 'refunded_minor', greatest(p_total, inv.refunded_minor),
    'commissions_voided', voided, 'commission_already_paid', commission_paid);
end $$;
revoke all on function public.billing_apply_refund(text, text, text, integer, uuid) from public, anon, authenticated;

-- ===== The Master's report =====
-- Recurring revenue (MRR) counts providers and franchises that are paid up and not set to cancel, at today's prices from the settings.
-- Cash counts the last 30 days of paid invoices minus refunds, in the settings currency.
create function public.get_billing_report() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s billing_settings%rowtype; v_paid integer; f_std integer; f_wl integer; v_cancel integer; f_cancel integer; v_hand integer;
begin
  if not app.is_master() then raise exception 'only the Master can see the billing report'; end if;
  select * into s from billing_settings;
  select count(distinct vendor_id) into v_paid from billing_subscriptions where app.billing_paid_status(status) and not cancel_at_period_end;
  select count(distinct vendor_id) into v_cancel from billing_subscriptions where app.billing_paid_status(status) and cancel_at_period_end;
  select count(distinct bs.franchise_id) filter (where f.plan = 'standard'), count(distinct bs.franchise_id) filter (where f.plan = 'white_label')
    into f_std, f_wl
  from billing_franchise_subscriptions bs join franchises f on f.id = bs.franchise_id where app.billing_paid_status(bs.status) and not bs.cancel_at_period_end;
  select count(distinct franchise_id) into f_cancel from billing_franchise_subscriptions where app.billing_paid_status(status) and cancel_at_period_end;
  select count(*) into v_hand from vendors v
  where v.pro_until > now() and not exists (select 1 from billing_subscriptions b where b.vendor_id = v.id and app.billing_paid_status(b.status));
  return jsonb_build_object(
    'currency', s.currency, 'billing_on', s.billing_on,
    'mrr_minor', v_paid * coalesce(s.pro_price_minor, 0) + f_std * coalesce(s.std_price_minor, 0) + f_wl * coalesce(s.wl_price_minor, 0),
    'provider_subscribers', v_paid, 'standard_franchises', f_std, 'white_label_franchises', f_wl,
    'cancelling', v_cancel + f_cancel,
    'pro_by_hand', v_hand, 'everyone_pro', (select everyone_pro from pro_settings),
    'revenue_30d_minor', coalesce((select sum(amount_minor - refunded_minor) from billing_invoices where paid_at > now() - interval '30 days' and currency = s.currency), 0),
    'refunded_30d_minor', coalesce((select sum(refunded_minor) from billing_invoices where paid_at > now() - interval '30 days' and currency = s.currency), 0),
    'failures', coalesce((
      select jsonb_agg(x order by x->>'last_failed_at' desc) from (
        select jsonb_build_object('invoice', bf.stripe_invoice_id, 'kind', case when bf.vendor_id is not null then 'provider' else 'franchise' end,
          'who', coalesce(v.shop_name, fr.name), 'amount_minor', bf.amount_minor, 'currency', bf.currency, 'attempts', bf.attempts, 'last_failed_at', bf.last_failed_at) x
        from billing_failures bf left join vendors v on v.id = bf.vendor_id left join franchises fr on fr.id = bf.franchise_id
        where bf.resolved_at is null order by bf.last_failed_at desc limit 50) q), '[]'::jsonb),
    'invoices', coalesce((
      select jsonb_agg(x order by x->>'paid_at' desc) from (
        select jsonb_build_object('invoice', bi.stripe_invoice_id, 'kind', case when bi.vendor_id is not null then 'provider' else 'franchise' end,
          'who', coalesce(v.shop_name, fr.name), 'amount_minor', bi.amount_minor, 'refunded_minor', bi.refunded_minor, 'currency', bi.currency, 'paid_at', bi.paid_at) x
        from billing_invoices bi left join vendors v on v.id = bi.vendor_id left join franchises fr on fr.id = bi.franchise_id
        order by bi.paid_at desc limit 50) q), '[]'::jsonb));
end $$;
revoke all on function public.get_billing_report() from public, anon;
grant execute on function public.get_billing_report() to authenticated;
