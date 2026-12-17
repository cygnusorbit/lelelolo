-- 0045: the Master switches each payment method on or off (Phase 32). First launch: cash only.
-- The switch is enforced here, in the database, so an old app or a hand-made call cannot use a method that is off.
-- Orders that already exist keep the method they were made with; only NEW orders and requests are checked.

create table payment_method_settings (
  method app.payment_method primary key,
  enabled boolean not null default false,
  updated_at timestamptz not null default now()
);
insert into payment_method_settings (method, enabled) values ('cash', true), ('bank_transfer', false), ('promptpay', false);
alter table payment_method_settings enable row level security;
revoke all on payment_method_settings from anon, authenticated;

-- Anyone may ask which methods are on (browsing customers and vendors need it); nothing else is exposed.
create function public.enabled_payment_methods() returns app.payment_method[]
language sql stable security definer set search_path = public as $$
  select coalesce(array_agg(method order by method), '{}'::app.payment_method[]) from payment_method_settings where enabled
$$;
revoke all on function public.enabled_payment_methods() from public;
grant execute on function public.enabled_payment_methods() to anon, authenticated;

create function public.set_payment_method_enabled(p_method app.payment_method, p_on boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the Master can change payment methods'; end if;
  if p_on is null then raise exception 'say whether the payment method is on or off'; end if;
  perform 1 from payment_method_settings for update;
  if not p_on and not exists (select 1 from payment_method_settings where enabled and method <> p_method) then
    raise exception 'at least one payment method must stay on';
  end if;
  update payment_method_settings set enabled = p_on, updated_at = now() where method = p_method;
end $$;
revoke all on function public.set_payment_method_enabled(app.payment_method, boolean) from public, anon;
grant execute on function public.set_payment_method_enabled(app.payment_method, boolean) to authenticated;

create function app.require_enabled_payment_method() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from payment_method_settings where method = new.payment_method and enabled) then
    raise exception 'this payment method is not available right now';
  end if;
  return new;
end $$;
create trigger orders_payment_method_on before insert on orders for each row execute function app.require_enabled_payment_method();
create trigger requests_payment_method_on before insert on service_requests for each row execute function app.require_enabled_payment_method();
