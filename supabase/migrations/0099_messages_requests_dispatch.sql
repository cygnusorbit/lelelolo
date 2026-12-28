-- 0099: Messages as templates, step 5e-2b group 2 (Request now and dispatch). Same texts, now sent through app.queue_message.
-- Only the queue_push calls change; the rest of each function is exactly as it was on TEST.
create or replace function app.push_on_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare cust uuid;
begin
  select customer_id into cust from service_requests where id = new.request_id;
  if cust is not null then perform app.queue_message(cust, 'request.new_offer', '{}'::jsonb, jsonb_build_object('requestId', new.request_id)); end if;
  return null;
end $$;

create or replace function app.ring_vendors(p_request uuid) returns integer language plpgsql security definer set search_path = public as $$
declare r service_requests%rowtype; v uuid; n integer := 0; k integer;
begin
  select * into r from service_requests where id = p_request and status = 'open' and now() < expires_at;
  if r.id is null then return 0; end if;
  for v in
    select ve.id from vendors ve
    where ve.franchise_id = r.franchise_id and ve.category_id = r.category_id and ve.online
      and app.vendor_can_answer(ve.id, r.id)
      and not exists (select 1 from request_rings g where g.request_id = r.id and g.vendor_id = ve.id)
  loop
    insert into request_rings (request_id, vendor_id) values (r.id, v) on conflict do nothing;
    get diagnostics k = row_count;
    if k = 1 then
      perform app.queue_message(v, 'request.job_nearby', '{}'::jsonb,
        jsonb_build_object('requestId', r.id, 'kind', 'request_now', 'expiresAtMs', (extract(epoch from r.expires_at) * 1000)::bigint));
      n := n + 1;
    end if;
  end loop;
  return n;
end $$;

create or replace function app.sweep_dispatch() returns integer language plpgsql security definer set search_path = public as $$
declare s dispatch_settings%rowtype; r record; o record; n integer := 0; k integer;
begin
  select * into s from dispatch_settings where id;
  for r in select id from service_requests where status = 'open' and now() < expires_at loop
    n := n + app.ring_vendors(r.id);
  end loop;

  for o in
    select ord.id, ord.vendor_id, ord.franchise_id from orders ord
    where ord.status = 'accepted' and ord.booked_start is not null
      and now() >= ord.booked_start - make_interval(mins => s.leave_lead_minutes) and now() < ord.booked_start
  loop
    insert into slot_alerts (order_id, kind, franchise_id) values (o.id, 'leave_now', o.franchise_id) on conflict do nothing;
    get diagnostics k = row_count;
    if k = 1 then
      perform app.queue_message(o.vendor_id, 'dispatch.time_to_leave', '{}'::jsonb, jsonb_build_object('orderId', o.id));
      n := n + 1;
    end if;
  end loop;

  for o in
    select ord.id, ord.vendor_id, ord.customer_id, ord.franchise_id from orders ord
    where ord.status = 'accepted' and ord.booked_start is not null
      and now() >= ord.booked_start + make_interval(mins => s.late_grace_minutes) and now() < ord.booked_start + interval '6 hours'
  loop
    insert into slot_alerts (order_id, kind, franchise_id) values (o.id, 'running_late', o.franchise_id) on conflict do nothing;
    get diagnostics k = row_count;
    if k = 1 then
      perform app.queue_message(o.customer_id, 'dispatch.provider_late', '{}'::jsonb, jsonb_build_object('orderId', o.id));
      perform app.queue_message(o.vendor_id, 'dispatch.running_late', '{}'::jsonb, jsonb_build_object('orderId', o.id));
      n := n + 2;
    end if;
  end loop;
  return n;
end $$;
