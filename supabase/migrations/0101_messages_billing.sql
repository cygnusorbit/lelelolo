-- 0101: Messages as templates, step 5e-2b group 4 (Pro and franchise billing). Same texts, now through app.queue_message.
-- The end date is passed as the value {date} in the same YYYY-MM-DD (UTC) form as before. Only the queue_push calls change.
create or replace function public.billing_apply_franchise_subscription(p_event text, p_event_at timestamptz, p_sub text, p_customer text, p_franchise uuid, p_status text, p_period_end timestamptz, p_cancel boolean)
returns jsonb language plpgsql security definer set search_path = public as $$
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
      perform app.queue_message(staff, 'franchise.plan_on', '{}'::jsonb, jsonb_build_object('kind', 'alerts'));
    end loop;
  end if;
  return jsonb_build_object('applied', true, 'franchise', f);
end $$;

create or replace function public.billing_apply_invoice(p_event text, p_invoice text, p_customer text, p_amount_minor integer, p_currency text, p_paid boolean, p_payment_intent text default null)
returns jsonb language plpgsql security definer set search_path = public as $$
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
      perform app.queue_message(v, 'pro.payment_failed', '{}'::jsonb, jsonb_build_object('kind', 'alerts'));
    else
      for staff in select id from profiles where role = 'franchise' and franchise_id = f loop
        perform app.queue_message(staff, 'franchise.plan_payment_failed', '{}'::jsonb, jsonb_build_object('kind', 'alerts'));
      end loop;
    end if;
  end if;
  return jsonb_build_object('applied', true, 'vendor', v, 'franchise', f, 'attempts', tries);
end $$;

create or replace function public.billing_apply_subscription(p_event text, p_event_at timestamptz, p_sub text, p_customer text, p_vendor uuid, p_status text, p_period_end timestamptz, p_cancel boolean)
returns jsonb language plpgsql security definer set search_path = public as $$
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
  if old.stripe_subscription_id is not null and old.event_at > p_event_at then return jsonb_build_object('applied', false, 'reason', 'older than the saved state'); end if;
  was_paid := coalesce(app.billing_paid_status(old.status), false);
  insert into billing_subscriptions (stripe_subscription_id, vendor_id, status, current_period_end, cancel_at_period_end, event_at)
  values (p_sub, v, p_status, p_period_end, coalesce(p_cancel, false), p_event_at)
  on conflict (stripe_subscription_id) do update set status = excluded.status, current_period_end = excluded.current_period_end,
    cancel_at_period_end = excluded.cancel_at_period_end, event_at = excluded.event_at, updated_at = now();
  if app.billing_paid_status(p_status) and p_period_end is not null then
    update vendors set pro_until = greatest(coalesce(pro_until, p_period_end), p_period_end) where id = v returning pro_until into until_new;
    if not was_paid then
      perform app.queue_message(v, 'pro.on', jsonb_build_object('date', to_char(until_new at time zone 'UTC', 'YYYY-MM-DD')), jsonb_build_object('kind', 'alerts'));
    end if;
  end if;
  return jsonb_build_object('applied', true, 'vendor', v);
end $$;

create or replace function public.grant_pro(p_vendor uuid, p_until timestamptz) returns void language plpgsql security definer set search_path = public as $$
declare v vendors;
begin
  select * into v from vendors where id = p_vendor;
  if v.id is null then raise exception 'provider not found'; end if;
  if not (app.is_master() or app.is_staff_of(v.franchise_id)) then raise exception 'not allowed'; end if;
  if p_until is not null and (p_until <= now() or p_until > now() + interval '3 years') then raise exception 'Pro end date must be in the future, within 3 years'; end if;
  update vendors set pro_until = p_until where id = v.id;
  if p_until is not null then
    perform app.queue_message(v.id, 'pro.granted', jsonb_build_object('date', to_char(p_until at time zone 'UTC', 'YYYY-MM-DD')), jsonb_build_object('kind', 'alerts'));
  end if;
end $$;
