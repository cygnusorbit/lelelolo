-- 0035: Stripe Billing, part C (Phase 25C): the Master sets a plan's price from the website. The billing-set-price Edge Function creates the new monthly
-- Price in Stripe (Stripe prices cannot be edited) and then saves its id and amount here. Both functions below are server-only (service role) and
-- check for the Master again themselves. People already subscribed keep the price they signed up at. The currency stays the one in the billing settings.

create table billing_price_history (
  id uuid primary key default gen_random_uuid(),
  plan text not null check (plan in ('pro', 'standard', 'white_label')),
  amount_minor integer not null check (amount_minor > 0),
  currency text not null,
  stripe_price_id text not null,
  set_by uuid,
  set_at timestamptz not null default now()
);
alter table billing_price_history enable row level security;
revoke all on billing_price_history from anon, authenticated;

-- What the Edge Function needs before it talks to Stripe: is the caller the Master, the settings currency, and the plan's current Price id.
create function public.billing_price_info(p_user uuid, p_plan text) returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare s billing_settings%rowtype;
begin
  if p_plan not in ('pro', 'standard', 'white_label') then raise exception 'unknown plan'; end if;
  if not coalesce((select role = 'master' from profiles where id = p_user), false) then return jsonb_build_object('is_master', false); end if;
  select * into s from billing_settings;
  return jsonb_build_object('is_master', true, 'currency', s.currency,
    'price_id', case p_plan when 'pro' then s.stripe_price_id when 'standard' then s.std_price_id else s.wl_price_id end);
end $$;
revoke all on function public.billing_price_info(uuid, text) from public, anon, authenticated;

-- Save the new price for a plan (after Stripe made it) and remember who set it.
create function public.billing_apply_price(p_user uuid, p_plan text, p_amount integer, p_price_id text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare cur text;
begin
  if p_plan not in ('pro', 'standard', 'white_label') then raise exception 'unknown plan'; end if;
  if not coalesce((select role = 'master' from profiles where id = p_user), false) then raise exception 'only the Master can change the billing settings'; end if;
  if p_amount is null or p_amount <= 0 then raise exception 'the price must be more than zero'; end if;
  if p_price_id is null or p_price_id !~ '^price_[A-Za-z0-9_]+$' then raise exception 'the Stripe price id looks wrong (it starts with price_)'; end if;
  update billing_settings set
    pro_price_minor = case when p_plan = 'pro' then p_amount else pro_price_minor end,
    stripe_price_id = case when p_plan = 'pro' then p_price_id else stripe_price_id end,
    std_price_minor = case when p_plan = 'standard' then p_amount else std_price_minor end,
    std_price_id = case when p_plan = 'standard' then p_price_id else std_price_id end,
    wl_price_minor = case when p_plan = 'white_label' then p_amount else wl_price_minor end,
    wl_price_id = case when p_plan = 'white_label' then p_price_id else wl_price_id end,
    updated_at = now()
  returning currency into cur;
  insert into billing_price_history (plan, amount_minor, currency, stripe_price_id, set_by) values (p_plan, p_amount, cur, p_price_id, p_user);
  return jsonb_build_object('plan', p_plan, 'price_minor', p_amount, 'price_id', p_price_id, 'currency', cur);
end $$;
revoke all on function public.billing_apply_price(uuid, text, integer, text) from public, anon, authenticated;
