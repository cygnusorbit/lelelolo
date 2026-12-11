-- 0023 (Phase 18): Request now rings nearby providers, admin-set search radius and timing, booked-slot reminders.
-- 1) dispatch_settings: the radius steps (default 3, 5, 10 km), when the search widens (2 and 4 minutes after the request), how many minutes
--    before a booked slot the provider is reminded to leave, and how many minutes after the start the customer is warned. The Master sets them on the website.
-- 2) New request: every approved, online provider of that category inside the first radius gets a push at once. When the radius widens, the providers
--    who are newly inside it get one too. Nobody is rung twice for the same request (request_rings). The push carries no price, address or note.
-- 3) Booked slots: "leave now" to the provider shortly before the start, "running late" to both sides when the provider has not tapped On my way
--    some minutes after the start. Each is sent once per order and time (slot_alerts); changing the time starts the reminders again.
-- 4) app.sweep_dispatch() does the widening and the reminders. It runs every minute (pg_cron where the project has it; see supabase/setup/dispatch_cron.sql).
-- Texts are plain and short, in English and Thai, same rule as 0009 and 0011.

-- ===== Settings (one row, the Master changes it on the website) =====
create table dispatch_settings (
  id boolean primary key default true check (id),
  radius_1_m integer not null default 3000 check (radius_1_m between 500 and 50000),
  radius_2_m integer not null default 5000 check (radius_2_m between 500 and 50000),
  radius_3_m integer not null default 10000 check (radius_3_m between 500 and 50000),
  widen_1_seconds integer not null default 120 check (widen_1_seconds between 30 and 540),
  widen_2_seconds integer not null default 240 check (widen_2_seconds between 60 and 570),
  leave_lead_minutes integer not null default 30 check (leave_lead_minutes between 5 and 240),
  late_grace_minutes integer not null default 10 check (late_grace_minutes between 1 and 60),
  updated_at timestamptz not null default now(),
  updated_by uuid references profiles(id) on delete set null,
  check (radius_1_m < radius_2_m and radius_2_m < radius_3_m),
  check (widen_1_seconds < widen_2_seconds)
);
insert into dispatch_settings default values;
alter table dispatch_settings enable row level security;
create policy dispatch_settings_read on dispatch_settings for select to authenticated using (true);
grant select on dispatch_settings to authenticated;
revoke insert, update, delete on dispatch_settings from anon, authenticated;

create function public.set_dispatch_settings(p_radius_1 integer, p_radius_2 integer, p_radius_3 integer, p_widen_1 integer, p_widen_2 integer, p_leave_lead integer, p_late_grace integer) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if p_radius_1 is null or p_radius_2 is null or p_radius_3 is null or p_radius_1 not between 500 and 50000 or p_radius_2 not between 500 and 50000 or p_radius_3 not between 500 and 50000 then
    raise exception 'search distances must be between 500 m and 50 km';
  end if;
  if not (p_radius_1 < p_radius_2 and p_radius_2 < p_radius_3) then raise exception 'each search distance must be larger than the one before'; end if;
  if p_widen_1 is null or p_widen_2 is null or p_widen_1 not between 30 and 540 or p_widen_2 not between 60 and 570 then raise exception 'widening times are out of range'; end if;
  if not (p_widen_1 < p_widen_2) then raise exception 'the second widening must come after the first'; end if;
  if p_leave_lead is null or p_leave_lead not between 5 and 240 or p_late_grace is null or p_late_grace not between 1 and 60 then raise exception 'reminder minutes are out of range'; end if;
  update dispatch_settings set radius_1_m = p_radius_1, radius_2_m = p_radius_2, radius_3_m = p_radius_3, widen_1_seconds = p_widen_1, widen_2_seconds = p_widen_2,
    leave_lead_minutes = p_leave_lead, late_grace_minutes = p_late_grace, updated_at = now(), updated_by = auth.uid()
  where id;
end $$;
revoke all on function public.set_dispatch_settings(integer, integer, integer, integer, integer, integer, integer) from public, anon;
grant execute on function public.set_dispatch_settings(integer, integer, integer, integer, integer, integer, integer) to authenticated;

-- The radius now comes from the settings (it was fixed at 3, 5 and 10 km in 0006). Requests live 10 minutes, so the widening times stay below that.
create or replace function app.request_radius_m(created timestamptz) returns integer language sql stable security definer set search_path = public as $$
  select case when now() < created + make_interval(secs => s.widen_1_seconds) then s.radius_1_m
              when now() < created + make_interval(secs => s.widen_2_seconds) then s.radius_2_m
              else s.radius_3_m end
  from dispatch_settings s where s.id
$$;
revoke all on function app.request_radius_m(timestamptz) from public, anon, authenticated;

-- ===== Who has been rung for which request =====
create table request_rings (
  request_id uuid not null references service_requests(id) on delete cascade,
  vendor_id uuid not null references vendors(id) on delete cascade,
  rung_at timestamptz not null default now(),
  primary key (request_id, vendor_id)
);
alter table request_rings enable row level security;
revoke all on request_rings from anon, authenticated;

-- Rings every provider who can answer the request now and has not been rung yet. Returns how many were rung.
create function app.ring_vendors(p_request uuid) returns integer language plpgsql security definer set search_path = public as $$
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
      perform app.queue_push(v, 'New job request nearby', 'Open the app and send your price. The request closes soon.', 'มีคำขอใช้บริการใกล้คุณ', 'เปิดแอปแล้วเสนอราคา คำขอจะปิดในไม่ช้า',
        jsonb_build_object('requestId', r.id, 'kind', 'request_now', 'expiresAtMs', (extract(epoch from r.expires_at) * 1000)::bigint));
      n := n + 1;
    end if;
  end loop;
  return n;
end $$;
revoke all on function app.ring_vendors(uuid) from public, anon, authenticated;

create function app.ring_on_request() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.ring_vendors(new.id);
  return null;
end $$;
revoke all on function app.ring_on_request() from public, anon, authenticated;
create trigger service_requests_ring after insert on service_requests for each row execute function app.ring_on_request();

-- ===== Booked-slot reminders =====
create table slot_alerts (
  order_id uuid not null references orders(id) on delete cascade,
  kind text not null check (kind in ('leave_now', 'running_late')),
  franchise_id uuid not null references franchises(id),
  created_at timestamptz not null default now(),
  primary key (order_id, kind)
);
alter table slot_alerts enable row level security;
create policy slot_alerts_staff on slot_alerts for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
grant select on slot_alerts to authenticated;
revoke insert, update, delete on slot_alerts from anon, authenticated;

-- A new booked time (the customer rescheduled) starts the reminders again.
create function app.reset_slot_alerts() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.booked_start is distinct from old.booked_start then delete from slot_alerts where order_id = new.id; end if;
  return null;
end $$;
revoke all on function app.reset_slot_alerts() from public, anon, authenticated;
create trigger orders_reset_slot_alerts after update of booked_start on orders for each row execute function app.reset_slot_alerts();

-- ===== The sweep: widening requests and booked-slot reminders =====
create function app.sweep_dispatch() returns integer language plpgsql security definer set search_path = public as $$
declare s dispatch_settings%rowtype; r record; o record; n integer := 0; k integer;
begin
  select * into s from dispatch_settings where id;
  for r in select id from service_requests where status = 'open' and now() < expires_at loop
    n := n + app.ring_vendors(r.id);
  end loop;

  -- "Leave now": the provider's accepted booking starts within the lead time and the provider has not set off.
  for o in
    select ord.id, ord.vendor_id, ord.franchise_id from orders ord
    where ord.status = 'accepted' and ord.booked_start is not null
      and now() >= ord.booked_start - make_interval(mins => s.leave_lead_minutes) and now() < ord.booked_start
  loop
    insert into slot_alerts (order_id, kind, franchise_id) values (o.id, 'leave_now', o.franchise_id) on conflict do nothing;
    get diagnostics k = row_count;
    if k = 1 then
      perform app.queue_push(o.vendor_id, 'Time to leave soon', 'Your booking starts soon. Tap On my way when you set off.', 'ใกล้ถึงเวลาออกเดินทาง', 'ใกล้ถึงเวลานัดแล้ว กดกำลังไปเมื่อออกเดินทาง', jsonb_build_object('orderId', o.id));
      n := n + 1;
    end if;
  end loop;

  -- "Running late": the start time and the grace are over and the provider still has not set off. Said once, to both sides.
  for o in
    select ord.id, ord.vendor_id, ord.customer_id, ord.franchise_id from orders ord
    where ord.status = 'accepted' and ord.booked_start is not null
      and now() >= ord.booked_start + make_interval(mins => s.late_grace_minutes) and now() < ord.booked_start + interval '6 hours'
  loop
    insert into slot_alerts (order_id, kind, franchise_id) values (o.id, 'running_late', o.franchise_id) on conflict do nothing;
    get diagnostics k = row_count;
    if k = 1 then
      perform app.queue_push(o.customer_id, 'Your provider may be late', 'They have not set off yet. You can message them or wait a little longer.', 'ผู้ให้บริการอาจมาช้า', 'ยังไม่ได้ออกเดินทาง คุณส่งข้อความหาหรือรอสักครู่ได้', jsonb_build_object('orderId', o.id));
      perform app.queue_push(o.vendor_id, 'You are running late', 'Tap On my way so the customer can follow you.', 'คุณมาช้ากว่ากำหนด', 'กดกำลังไป เพื่อให้ลูกค้าติดตามคุณได้', jsonb_build_object('orderId', o.id));
      n := n + 2;
    end if;
  end loop;
  return n;
end $$;
revoke all on function app.sweep_dispatch() from public, anon, authenticated;

do $$ begin
  if exists (select 1 from pg_extension where extname = 'pg_cron') then
    perform cron.schedule('lelelolo-dispatch-sweep', '* * * * *', 'select app.sweep_dispatch()');
  end if;
end $$;
