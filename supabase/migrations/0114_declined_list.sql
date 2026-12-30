-- 0114: Kitchen / BackStore, the list Declined. Plan: section 7, "Kitchen / BackStore" (asked for by the user 2026-12-31).
-- An order the shop declined while it was New stays visible for 24 hours (change the interval in store_board). It is read only.
alter table orders add column declined_at timestamptz;
-- Older declines: cancelled by the vendor without a strike, because a strike is given only after accepting (0014).
select set_config('app.order_internal', '1', true);
update orders o set declined_at = o.cancelled_at where o.status = 'cancelled' and o.cancel_reason = 'vendor' and not exists (select 1 from vendor_strikes s where s.order_id = o.id);
select set_config('app.order_internal', '', true);

-- As in 0113, and it stamps declined_at (nobody can type it).
create or replace function app.enforce_order_rules() returns trigger language plpgsql set search_path = public as $$
declare
  caller uuid := auth.uid();
  internal boolean := coalesce(current_setting('app.order_internal', true), '') = '1';
begin
  if caller is not null and not app.is_master() and not internal then
    if new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id
       or new.franchise_id is distinct from old.franchise_id or new.booked_start is distinct from old.booked_start
       or new.booked_end is distinct from old.booked_end or new.payment_method is distinct from old.payment_method
       or new.rounded_lat is distinct from old.rounded_lat or new.rounded_lng is distinct from old.rounded_lng
       or new.created_at is distinct from old.created_at
       or new.cancelled_at is distinct from old.cancelled_at or new.cancelled_by is distinct from old.cancelled_by
       or new.cancel_reason is distinct from old.cancel_reason or new.reschedule_count is distinct from old.reschedule_count
       or new.completion_confirmed_at is distinct from old.completion_confirmed_at or new.completion_method is distinct from old.completion_method
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at
       or new.fulfilment is distinct from old.fulfilment or new.coupon_code is distinct from old.coupon_code or new.discount_minor is distinct from old.discount_minor
       or new.ready_at is distinct from old.ready_at or new.declined_at is distinct from old.declined_at then
      raise exception 'order details are fixed; cancel and place a new order';
    end if;
  end if;
  if new.approved_extras_minor is distinct from old.approved_extras_minor and pg_trigger_depth() < 2 then
    raise exception 'extras change only through customer approval';
  end if;
  if caller is not null and caller = old.customer_id and caller <> old.vendor_id and not app.is_master() and not internal then
    if new.status is distinct from old.status and new.status <> 'cancelled' then
      raise exception 'customers may only cancel an order';
    end if;
    if new.proof_photo_count is distinct from old.proof_photo_count then
      raise exception 'customers cannot change proof photos';
    end if;
  end if;
  if new.status is distinct from old.status then
    if not (
      (old.status = 'requested'  and new.status in ('accepted','cancelled')) or
      (old.status = 'accepted'   and new.status in ('on_the_way','started','cancelled')) or
      (old.status = 'on_the_way' and new.status in ('arrived','cancelled')) or
      (old.status = 'arrived'    and new.status in ('started','cancelled')) or
      (old.status = 'started'    and new.status in ('done','cancelled'))
    ) then
      raise exception 'illegal order transition % -> %', old.status, new.status;
    end if;
    if new.status = 'done' and new.proof_photo_count < 1 then
      raise exception 'proof photo required to mark done';
    end if;
    if new.status = 'cancelled' then
      new.cancelled_at := now();
      if not internal then
        new.cancelled_by := caller;
        new.cancel_reason := case when caller = old.vendor_id or app.works_at(old.vendor_id) then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
      -- Declined: the shop said no while the order was still New. A later cancellation is not a decline.
      if old.status = 'requested' and new.cancel_reason = 'vendor' then new.declined_at := now(); end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor or new.currency is distinct from old.currency or new.delivery_fee_minor is distinct from old.delivery_fee_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;
-- As in 0113, plus the orders declined in the last 24 hours. A declined order has nothing to collect.
create or replace function public.store_board() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare shop uuid := app.my_shop(); v vendors%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = shop;
  if v.id is null or (v.id = auth.uid() and not app.has_shop(v.id)) then return null; end if;
  return jsonb_build_object(
    'shop_name', v.shop_name,
    'kitchen', coalesce((select c.is_restaurant from categories c where c.id = v.category_id), false),
    'is_vendor', v.id = auth.uid(),
    'drivers', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone,
                           'open_jobs', (select count(*) from orders o where o.vendor_id = v.id and o.assigned_driver = m.driver_id and o.status not in ('done', 'cancelled'))) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = v.id), '[]'::jsonb),
    'orders', coalesce((select jsonb_agg(jsonb_build_object(
                          'id', o.id, 'status', o.status, 'created_at', o.created_at, 'ready_at', o.ready_at, 'fulfilment', o.fulfilment, 'driver_id', o.assigned_driver, 'declined_at', o.declined_at,
                          'collect_minor', case when o.fulfilment = 'pickup' and o.payment_method = 'cash' and o.status <> 'cancelled' then o.locked_price_minor + o.approved_extras_minor end,
                          'currency', o.currency,
                          'items', (select jsonb_agg(jsonb_build_object('title', i.title, 'quantity', i.quantity, 'choices', (select coalesce(jsonb_agg(c->>'title'), '[]'::jsonb) from jsonb_array_elements(i.choices) c)) order by i.title, i.id)
                                    from order_items i where i.order_id = o.id)) order by o.created_at)
                        from orders o where o.vendor_id = v.id and app.is_store_order(o)
                          and (o.status not in ('done', 'cancelled') or o.declined_at > now() - interval '24 hours')), '[]'::jsonb));
end $$;
