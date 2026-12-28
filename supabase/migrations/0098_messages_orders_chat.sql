-- 0098: Messages as templates, step 5e-2b group 1 (orders and chat). The same texts, now sent through app.queue_message (0097).
-- Only the queue_push call in each function changes; the rest of each function is exactly as it was on TEST.
create or replace function app.push_on_message() returns trigger language plpgsql security definer set search_path = public as $$
declare m uuid; oid uuid;
begin
  select order_id into oid from conversations where id = new.conversation_id;
  for m in select user_id from conversation_members where conversation_id = new.conversation_id and user_id <> new.sender_id loop
    perform app.queue_message(m, 'chat.new_message', '{}'::jsonb, jsonb_build_object('conversationId', new.conversation_id, 'orderId', oid));
  end loop;
  return null;
end $$;

create or replace function app.push_on_order_insert() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'requested' then
    perform app.queue_message(new.vendor_id, 'order.new_request', '{}'::jsonb, jsonb_build_object('orderId', new.id));
  elsif new.status = 'accepted' then
    perform app.queue_message(new.vendor_id, 'order.offer_chosen', '{}'::jsonb, jsonb_build_object('orderId', new.id));
  end if;
  return null;
end $$;

create or replace function app.push_on_order_status() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.status is not distinct from old.status then return null; end if;
  if new.status = 'accepted' then perform app.queue_message(new.customer_id, 'order.accepted', '{}'::jsonb, d);
  elsif new.status = 'on_the_way' then perform app.queue_message(new.customer_id, 'order.on_the_way', '{}'::jsonb, d);
  elsif new.status = 'arrived' then perform app.queue_message(new.customer_id, 'order.arrived', '{}'::jsonb, d);
  elsif new.status = 'done' then perform app.queue_message(new.customer_id, 'order.work_done', '{}'::jsonb, d);
  elsif new.status = 'cancelled' then
    if auth.uid() is distinct from new.customer_id then perform app.queue_message(new.customer_id, 'order.cancelled', '{}'::jsonb, d); end if;
    if auth.uid() is distinct from new.vendor_id then perform app.queue_message(new.vendor_id, 'order.cancelled', '{}'::jsonb, d); end if;
  end if;
  return null;
end $$;

create or replace function public.open_dispute(p_order uuid, p_reason text) returns uuid language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); o orders%rowtype; new_id uuid; other uuid;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into o from orders where id = p_order and (customer_id = caller or vendor_id = caller);
  if o.id is null then raise exception 'order not found'; end if;
  if o.status <> 'done' then raise exception 'only finished orders can be disputed'; end if;
  if o.created_at < now() - interval '30 days' then raise exception 'this order is too old to dispute'; end if;
  if p_reason is null or char_length(trim(p_reason)) < 3 then raise exception 'say what went wrong'; end if;
  if char_length(p_reason) > 500 then raise exception 'the reason is too long'; end if;
  if exists (select 1 from order_disputes where order_id = p_order and status = 'open') then raise exception 'this order already has an open dispute'; end if;
  insert into order_disputes (franchise_id, order_id, opened_by, reason) values (o.franchise_id, o.id, caller, trim(p_reason)) returning id into new_id;
  other := case when caller = o.customer_id then o.vendor_id else o.customer_id end;
  perform app.queue_message(other, 'order.problem_reported', '{}'::jsonb, jsonb_build_object('kind', 'orders', 'order_id', o.id));
  return new_id;
end $$;

create or replace function public.reschedule_order(p_order uuid, p_start timestamptz) returns void language plpgsql security definer set search_path = public as $$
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
  perform app.queue_message(o.vendor_id, 'order.rescheduled', '{}'::jsonb, jsonb_build_object('orderId', o.id));
end $$;
