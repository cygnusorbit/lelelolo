-- Step 5e-2b group 7: the driver and Team messages from 0050 use message templates. Texts are copied word for word.

insert into message_templates (key, title_en, body_en) values
  ('job.new', 'New job', 'The shop assigned you a job. Open the app to see it.'),
  ('job.taken_off', 'A job was taken off you', 'The shop gave it to someone else.'),
  ('team.driver_joined', 'A driver joined your Team', 'Open Team to assign jobs.')
on conflict (key) do nothing;

insert into message_template_texts (key, language_code, title, body, source) values
  ('job.new', 'th', 'มีงานใหม่', 'ร้านมอบหมายงานให้คุณ เปิดแอปเพื่อดูงาน', 'typed'),
  ('job.taken_off', 'th', 'งานถูกย้ายออกจากคุณ', 'ร้านมอบหมายให้คนอื่น', 'typed'),
  ('team.driver_joined', 'th', 'มีคนขับเข้าร่วมทีมของคุณ', 'เปิดทีมเพื่อมอบหมายงาน', 'typed')
on conflict (key, language_code) do nothing;

create or replace function app.push_on_assignment() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.assigned_driver is not distinct from old.assigned_driver then return null; end if;
  if old.assigned_driver is not null and exists (select 1 from team_members m where m.vendor_id = new.vendor_id and m.driver_id = old.assigned_driver) then
    perform app.queue_message(old.assigned_driver, 'job.taken_off', '{}'::jsonb, d);
  end if;
  if new.assigned_driver is not null then
    perform app.queue_message(new.assigned_driver, 'job.new', '{}'::jsonb, d);
  end if;
  return null;
end $$;

create or replace function app.push_on_team_join() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.queue_message(new.vendor_id, 'team.driver_joined', '{}'::jsonb, jsonb_build_object('screen', 'team'));
  return null;
end $$;
