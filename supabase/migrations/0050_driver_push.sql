-- 0050: push for drivers (Phase 38).
-- A driver hears about a new job (the order opens when the notification is tapped, as for any order news). A driver who is still on the Team and loses a job hears that too.
-- When a driver leaves or is removed, the jobs are freed by app.free_driver_orders after the Team row is gone, so that person gets nothing.
create function app.push_on_assignment() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.assigned_driver is not distinct from old.assigned_driver then return null; end if;
  if old.assigned_driver is not null and exists (select 1 from team_members m where m.vendor_id = new.vendor_id and m.driver_id = old.assigned_driver) then
    perform app.queue_push(old.assigned_driver, 'A job was taken off you', 'The shop gave it to someone else.', 'งานถูกย้ายออกจากคุณ', 'ร้านมอบหมายให้คนอื่น', d);
  end if;
  if new.assigned_driver is not null then
    perform app.queue_push(new.assigned_driver, 'New job', 'The shop assigned you a job. Open the app to see it.', 'มีงานใหม่', 'ร้านมอบหมายงานให้คุณ เปิดแอปเพื่อดูงาน', d);
  end if;
  return null;
end $$;
create trigger orders_push_assignment after update of assigned_driver on orders for each row execute function app.push_on_assignment();

-- The vendor hears that a driver accepted the invitation. The tap opens the Team screen (data.screen = 'team').
create function app.push_on_team_join() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.queue_push(new.vendor_id, 'A driver joined your Team', 'Open Team to assign jobs.', 'มีคนขับเข้าร่วมทีมของคุณ', 'เปิดทีมเพื่อมอบหมายงาน', jsonb_build_object('screen', 'team'));
  return null;
end $$;
create trigger team_members_push_join after insert on team_members for each row execute function app.push_on_team_join();

revoke all on function app.push_on_assignment(), app.push_on_team_join() from public, anon, authenticated;
