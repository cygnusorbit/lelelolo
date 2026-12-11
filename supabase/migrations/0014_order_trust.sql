-- 0014: order trust features (Phase 10).
-- Shows-up guarantee (strikes, compensation), free rescheduling, completion confirmation (4-digit code or customer "Job done"),
-- vendor marks paid / customer confirms. Follows docs/MASTER_PLAN.md Phase 10. Tested by packages/db-tests/src/trust.test.ts.

-- ===== Rules the franchise can change =====
alter table franchises
  add column reschedule_window_minutes integer not null default 120 check (reschedule_window_minutes between 0 and 1440),
  add column no_show_grace_minutes integer not null default 30 check (no_show_grace_minutes between 5 and 240),
  add column late_cancel_minutes integer not null default 120 check (late_cancel_minutes between 0 and 2880);

alter table orders
  add column cancelled_at timestamptz,
  add column cancelled_by uuid references profiles(id),
  add column cancel_reason text check (cancel_reason is null or cancel_reason in ('customer', 'vendor', 'vendor_no_show', 'staff')),
  add column reschedule_count integer not null default 0 check (reschedule_count between 0 and 2),
  add column completion_confirmed_at timestamptz,
  add column completion_method text check (completion_method is null or completion_method in ('code', 'customer')),
  add column vendor_paid_at timestamptz,
  add column customer_paid_confirmed_at timestamptz;

-- The 4-digit code is private to the customer. The provider asks for it at the door; it proves the customer was there.
create table order_completion_codes (
  order_id uuid primary key references orders(id) on delete cascade,
  customer_id uuid not null references profiles(id),
  code text not null check (code ~ '^[0-9]{4}$')
);
create function app.make_completion_code() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into order_completion_codes (order_id, customer_id, code) values (new.id, new.customer_id, lpad((floor(random() * 10000))::integer::text, 4, '0'));
  return new;
end $$;
create trigger orders_completion_code after insert on orders for each row execute function app.make_completion_code();
insert into order_completion_codes (order_id, customer_id, code)
  select o.id, o.customer_id, lpad((floor(random() * 10000))::integer::text, 4, '0') from orders o on conflict do nothing;

-- ===== Vendor strikes =====
create table vendor_strikes (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  vendor_id uuid not null references vendors(id) on delete cascade,
  order_id uuid not null references orders(id) on delete cascade,
  kind text not null check (kind in ('no_show', 'late_cancel', 'vendor_cancel')),
  voided boolean not null default false,
  created_at timestamptz not null default now(),
  unique (order_id, kind)
);
create index vendor_strikes_vendor_idx on vendor_strikes (vendor_id) where not voided;

-- Public face of reliability: only counts, filtered to the viewer's own area.
create view vendor_reliability as
  select v.id as vendor_id, v.franchise_id,
         (select count(*)::integer from orders o where o.vendor_id = v.id and o.status = 'done') as done_count,
         (select count(*)::integer from vendor_strikes s where s.vendor_id = v.id and not s.voided) as strike_count,
         case when (select count(*) from orders o where o.vendor_id = v.id and o.status = 'done')
                 + (select count(*) from vendor_strikes s where s.vendor_id = v.id and not s.voided) = 0 then null
              else round(100.0 * (select count(*) from orders o where o.vendor_id = v.id and o.status = 'done')
                 / ((select count(*) from orders o where o.vendor_id = v.id and o.status = 'done')
                    + (select count(*) from vendor_strikes s where s.vendor_id = v.id and not s.voided)))::integer end as score
  from vendors v
  where app.is_master() or v.franchise_id = app.my_franchise();

-- Compensation for the customer, editable by the Master like every other reward.
insert into reward_rules (action, audience, coins) values ('vendor_no_show', 'customer', 50), ('vendor_late_cancel', 'customer', 30) on conflict do nothing;

-- ===== Order rules (replaces 0003/0010): new columns change only through the functions below =====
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
       or new.vendor_paid_at is distinct from old.vendor_paid_at or new.customer_paid_confirmed_at is distinct from old.customer_paid_confirmed_at then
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
        new.cancel_reason := case when caller = old.vendor_id then 'vendor' when caller = old.customer_id then 'customer' else 'staff' end;
      end if;
    end if;
  end if;
  if new.locked_price_minor is distinct from old.locked_price_minor then
    raise exception 'price is locked';
  end if;
  return new;
end $$;

-- A provider who cancels an order they had accepted gets a strike; close to the time it is a late cancel and the customer is compensated.
create function app.on_order_cancelled() returns trigger language plpgsql security definer set search_path = public as $$
declare late_min integer; kind text;
begin
  if new.status = 'cancelled' and old.status is distinct from 'cancelled' and new.cancel_reason = 'vendor' and old.status <> 'requested' then
    select late_cancel_minutes into late_min from franchises where id = new.franchise_id;
    kind := case when new.booked_start is not null and new.booked_start - now() < make_interval(mins => late_min) then 'late_cancel' else 'vendor_cancel' end;
    insert into vendor_strikes (franchise_id, vendor_id, order_id, kind) values (new.franchise_id, new.vendor_id, new.id, kind) on conflict do nothing;
    if kind = 'late_cancel' then perform app.award(new.customer_id, 'vendor_late_cancel', 'customer'); end if;
  end if;
  return new;
end $$;
create trigger orders_cancel_strikes after update of status on orders for each row execute function app.on_order_cancelled();

-- ===== Helpers =====
-- Is the whole slot inside one of the provider's working windows (franchise time zone)?
create function app.slot_in_schedule(p_vendor uuid, p_start timestamptz, p_end timestamptz) returns boolean
language plpgsql stable security definer set search_path = public as $$
declare v vendors%rowtype; tz text; l_start timestamp; l_end timestamp; dow integer; smin integer; emin integer;
begin
  select * into v from vendors where id = p_vendor;
  select timezone into tz from franchises where id = v.franchise_id;
  l_start := p_start at time zone tz; l_end := p_end at time zone tz;
  if l_start::date <> l_end::date then return false; end if;
  dow := extract(dow from l_start)::integer;
  smin := extract(hour from l_start)::integer * 60 + extract(minute from l_start)::integer;
  emin := extract(hour from l_end)::integer * 60 + extract(minute from l_end)::integer;
  return exists (
    select 1 from jsonb_array_elements(v.schedule) s
    where (s->>'weekday')::integer = dow
      and smin >= split_part(s->>'start', ':', 1)::integer * 60 + split_part(s->>'start', ':', 2)::integer
      and emin <= split_part(s->>'end', ':', 1)::integer * 60 + split_part(s->>'end', ':', 2)::integer);
end $$;
revoke all on function app.slot_in_schedule(uuid, timestamptz, timestamptz) from public, anon, authenticated;

-- ===== Reschedule (customer, free inside the window set by the franchise) =====
create function public.reschedule_order(p_order uuid, p_start timestamptz) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; f franchises%rowtype; span interval;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  if o.customer_id <> auth.uid() then raise exception 'not allowed'; end if;
  if o.booked_start is null then raise exception 'only bookings with a time can be rescheduled'; end if;
  if o.status not in ('requested', 'accepted') then raise exception 'this order can no longer be changed'; end if;
  select * into f from franchises where id = o.franchise_id;
  if o.booked_start - now() < make_interval(mins => f.reschedule_window_minutes) then raise exception 'too late to reschedule'; end if;
  if o.reschedule_count >= 2 then raise exception 'you can reschedule only twice'; end if;
  if p_start is null or p_start <= now() then raise exception 'choose a time in the future'; end if;
  span := o.booked_end - o.booked_start;
  if not app.slot_in_schedule(o.vendor_id, p_start, p_start + span) then raise exception 'the provider is not working at that time'; end if;
  perform pg_advisory_xact_lock(hashtext(o.vendor_id::text));
  if exists (select 1 from orders x where x.vendor_id = o.vendor_id and x.id <> o.id and x.status <> 'cancelled' and x.booked_start is not null
             and tstzrange(x.booked_start, x.booked_end) && tstzrange(p_start, p_start + span)) then
    raise exception 'that time slot is already booked';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set booked_start = p_start, booked_end = p_start + span, reschedule_count = reschedule_count + 1 where id = p_order;
  perform set_config('app.order_internal', '', true);
  perform app.queue_push(o.vendor_id, 'Booking time changed', '', 'เวลานัดหมายเปลี่ยนแปลง', '', jsonb_build_object('orderId', o.id));
end $$;

-- ===== Shows-up guarantee: the customer reports a provider who did not come =====
create function public.report_no_show(p_order uuid) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; f franchises%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  if o.customer_id <> auth.uid() then raise exception 'not allowed'; end if;
  if o.booked_start is null or o.status not in ('accepted', 'on_the_way') then raise exception 'this order cannot be reported as a no-show'; end if;
  select * into f from franchises where id = o.franchise_id;
  if now() < o.booked_start + make_interval(mins => f.no_show_grace_minutes) then raise exception 'please wait a little longer before reporting'; end if;
  perform set_config('app.order_internal', '1', true);
  update orders set status = 'cancelled', cancelled_by = o.customer_id, cancel_reason = 'vendor_no_show' where id = p_order;
  perform set_config('app.order_internal', '', true);
  insert into vendor_strikes (franchise_id, vendor_id, order_id, kind) values (o.franchise_id, o.vendor_id, o.id, 'no_show') on conflict do nothing;
  perform app.award(o.customer_id, 'vendor_no_show', 'customer');
end $$;

-- ===== Completion: the provider enters the customer's 4-digit code, or the customer says "Job done" =====
create function public.confirm_completion(p_order uuid, p_code text default null) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype; real_code text; method text;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  if auth.uid() not in (o.customer_id, o.vendor_id) then raise exception 'not allowed'; end if;
  if o.status not in ('started', 'done') then raise exception 'the job has not started yet'; end if;
  if o.completion_confirmed_at is not null then return; end if;
  if auth.uid() = o.vendor_id then
    select code into real_code from order_completion_codes where order_id = p_order;
    if p_code is null or p_code is distinct from real_code then raise exception 'wrong code'; end if;
    method := 'code';
  else
    method := 'customer';
  end if;
  perform set_config('app.order_internal', '1', true);
  update orders set completion_confirmed_at = now(), completion_method = method where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;

-- ===== Payment: the provider marks it paid, the customer confirms =====
create function public.mark_paid(p_order uuid) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  if o.vendor_id <> auth.uid() then raise exception 'not allowed'; end if;
  if o.status not in ('started', 'done') then raise exception 'the job has not started yet'; end if;
  perform set_config('app.order_internal', '1', true);
  update orders set vendor_paid_at = coalesce(vendor_paid_at, now()) where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;
create function public.confirm_payment(p_order uuid) returns void
language plpgsql security definer set search_path = public as $$
declare o orders%rowtype;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order;
  if o.id is null then raise exception 'order not found'; end if;
  if o.customer_id <> auth.uid() then raise exception 'not allowed'; end if;
  if o.vendor_paid_at is null then raise exception 'the provider has not marked this paid yet'; end if;
  perform set_config('app.order_internal', '1', true);
  update orders set customer_paid_confirmed_at = coalesce(customer_paid_confirmed_at, now()) where id = p_order;
  perform set_config('app.order_internal', '', true);
end $$;

-- ===== Franchise staff: change the rules, void a wrong strike =====
create function public.set_order_rules(p_franchise uuid, p_reschedule integer, p_grace integer, p_late integer) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'not allowed'; end if;
  if p_reschedule not between 0 and 1440 or p_grace not between 5 and 240 or p_late not between 0 and 2880 then raise exception 'value out of range'; end if;
  update franchises set reschedule_window_minutes = p_reschedule, no_show_grace_minutes = p_grace, late_cancel_minutes = p_late where id = p_franchise;
end $$;
create function public.void_strike(p_strike uuid) returns void
language plpgsql security definer set search_path = public as $$
declare s vendor_strikes%rowtype;
begin
  select * into s from vendor_strikes where id = p_strike;
  if s.id is null then raise exception 'strike not found'; end if;
  if not (app.is_master() or app.is_staff_of(s.franchise_id)) then raise exception 'not allowed'; end if;
  update vendor_strikes set voided = true where id = p_strike;
end $$;

-- ===== Access =====
alter table order_completion_codes enable row level security;
alter table vendor_strikes enable row level security;
create policy completion_codes_customer on order_completion_codes for select to authenticated using (customer_id = auth.uid());
create policy strikes_read on vendor_strikes for select to authenticated using (vendor_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
grant select on order_completion_codes, vendor_strikes, vendor_reliability to authenticated;

revoke all on function public.reschedule_order(uuid, timestamptz) from public, anon;
revoke all on function public.report_no_show(uuid) from public, anon;
revoke all on function public.confirm_completion(uuid, text) from public, anon;
revoke all on function public.mark_paid(uuid) from public, anon;
revoke all on function public.confirm_payment(uuid) from public, anon;
revoke all on function public.set_order_rules(uuid, integer, integer, integer) from public, anon;
revoke all on function public.void_strike(uuid) from public, anon;
grant execute on function public.reschedule_order(uuid, timestamptz) to authenticated;
grant execute on function public.report_no_show(uuid) to authenticated;
grant execute on function public.confirm_completion(uuid, text) to authenticated;
grant execute on function public.mark_paid(uuid) to authenticated;
grant execute on function public.confirm_payment(uuid) to authenticated;
grant execute on function public.set_order_rules(uuid, integer, integer, integer) to authenticated;
grant execute on function public.void_strike(uuid) to authenticated;
