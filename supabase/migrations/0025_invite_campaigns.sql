-- 0025 (Phase 20A): vendor invitation campaigns, tracking links, follow-ups, opt-out and QR poster codes.
-- A franchise (or the Master for a franchise) uploads people who agreed to be contacted, picks a message and a channel, and the system queues the messages:
-- the invite, a reminder, a nudge to finish the shop, "you're live" and a first-job tip. Nothing is sent from here: the website shows what is ready to send
-- and staff mark it sent (a later phase plugs real SMS, LINE and email senders into the same queue).
-- Rules built in (PDPA and anti-spam): a consent source is required for every upload, every message carries a stop link, a stop (or a staff entry) puts the
-- person on a do-not-contact list that blocks every campaign, and a person gets at most N messages in 30 days (the Master sets N).
-- The funnel records invited, opened, signed up, approved, first job and still active after 30 days for each campaign (a poster is a campaign with one tracking code).

create table campaign_settings (
  id boolean primary key default true check (id),
  link_base text not null default 'https://lelelolo.com' check (char_length(link_base) <= 200 and link_base ~ '^https?://[^[:space:]/]+[^[:space:]]*$'),
  cap_per_30_days integer not null default 3 check (cap_per_30_days between 1 and 20),
  reminder_after_days integer not null default 2 check (reminder_after_days between 1 and 30),
  nudge_after_days integer not null default 3 check (nudge_after_days between 1 and 30)
);
insert into campaign_settings (id) values (true);

create table invite_campaigns (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid not null references franchises(id),
  name text not null check (char_length(name) between 1 and 80),
  channel text not null check (channel in ('sms', 'line', 'email', 'poster')),
  language text not null default 'th' check (language in ('en', 'th')),
  template text check (template is null or char_length(template) <= 400),
  status text not null default 'active' check (status in ('active', 'stopped')),
  send_at timestamptz not null default now(),
  created_by uuid references profiles(id),
  created_at timestamptz not null default now()
);

create table invite_recipients (
  id uuid primary key default gen_random_uuid(),
  campaign_id uuid not null references invite_campaigns(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  name text not null default '' check (char_length(name) <= 80),
  contact text not null check (char_length(contact) between 3 and 120),
  consent_source text not null check (char_length(consent_source) between 3 and 100),
  token text not null unique default substr(replace(gen_random_uuid()::text, '-', ''), 1, 16) check (token ~ '^[0-9a-f]{16}$'),
  open_count integer not null default 0,
  invited_at timestamptz,
  opened_at timestamptz,
  signed_up_at timestamptz,
  approved_at timestamptz,
  first_job_at timestamptz,
  active30_at timestamptz,
  opted_out_at timestamptz,
  user_id uuid references profiles(id),
  created_at timestamptz not null default now(),
  unique (campaign_id, contact)
);
create index invite_recipients_user_idx on invite_recipients (user_id) where user_id is not null;
create index invite_recipients_contact_idx on invite_recipients (contact);

create table campaign_messages (
  id uuid primary key default gen_random_uuid(),
  recipient_id uuid not null references invite_recipients(id) on delete cascade,
  campaign_id uuid not null references invite_campaigns(id) on delete cascade,
  franchise_id uuid not null references franchises(id),
  step text not null check (step in ('invite', 'reminder', 'nudge', 'live', 'tip')),
  channel text not null check (channel in ('sms', 'line', 'email')),
  contact text not null,
  body text not null,
  due_at timestamptz not null,
  status text not null default 'queued' check (status in ('queued', 'sent', 'skipped')),
  skip_reason text,
  sent_at timestamptz,
  created_at timestamptz not null default now(),
  unique (recipient_id, step)
);
create index campaign_messages_ready_idx on campaign_messages (franchise_id, due_at) where status = 'queued';
create index campaign_messages_contact_idx on campaign_messages (contact);

create table do_not_contact (
  contact text primary key,
  source text not null check (char_length(source) <= 100),
  created_at timestamptz not null default now()
);

alter table campaign_settings enable row level security;
alter table invite_campaigns enable row level security;
alter table invite_recipients enable row level security;
alter table campaign_messages enable row level security;
alter table do_not_contact enable row level security;
create policy campaign_settings_read on campaign_settings for select to authenticated using (true);
create policy invite_campaigns_read on invite_campaigns for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
create policy invite_recipients_read on invite_recipients for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
create policy campaign_messages_read on campaign_messages for select to authenticated using (app.is_master() or app.is_staff_of(franchise_id));
create policy do_not_contact_read on do_not_contact for select to authenticated using (app.is_master());
revoke all on campaign_settings, invite_campaigns, invite_recipients, campaign_messages, do_not_contact from anon, authenticated;
grant select on campaign_settings, invite_campaigns, invite_recipients, campaign_messages, do_not_contact to authenticated;

-- ===== Helpers =====
-- The contact in one form, or null when it cannot be one. Phones become +66..., emails are lower case, LINE ids lose the @.
create function app.normalize_contact(p_channel text, p_raw text) returns text language plpgsql immutable set search_path = public as $$
declare s text := btrim(coalesce(p_raw, '')); d text;
begin
  if p_channel = 'sms' then
    d := regexp_replace(s, '[^0-9]', '', 'g');
    if d = '' then return null; end if;
    if left(s, 1) = '+' then null;
    elsif left(d, 2) = '00' then d := substr(d, 3);
    elsif left(d, 1) = '0' then d := '66' || substr(d, 2);
    elsif left(d, 2) <> '66' then d := '66' || d;
    end if;
    return case when char_length(d) between 8 and 15 then '+' || d else null end;
  elsif p_channel = 'email' then
    s := lower(s);
    return case when char_length(s) <= 120 and s ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$' then s else null end;
  elsif p_channel = 'line' then
    return case when s ~ '^@?[A-Za-z0-9._-]{3,60}$' then lower(regexp_replace(s, '^@', '')) else null end;
  end if;
  return null;
end $$;

create function app.campaign_staff(p_franchise uuid) returns boolean language sql stable security definer set search_path = public as $$
  select app.is_master() or app.is_staff_of(p_franchise)
$$;
revoke all on function app.campaign_staff(uuid) from public, anon;
grant execute on function app.campaign_staff(uuid) to authenticated;

-- The wording of one message. The invite uses the campaign's own text, else the franchise's invite message (Phase 19), else the platform's.
create function app.campaign_body(p_recipient uuid, p_step text) returns text language plpgsql stable security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; f franchises; s campaign_settings; th boolean; nm text; link text; tpl text; body text;
begin
  select * into r from invite_recipients where id = p_recipient;
  select * into c from invite_campaigns where id = r.campaign_id;
  select * into f from franchises where id = c.franchise_id;
  select * into s from campaign_settings;
  th := c.language = 'th';
  nm := coalesce(nullif(r.name, ''), case when th then 'คุณ' else 'there' end);
  link := s.link_base || '/invite/' || r.token;
  if p_step = 'invite' then
    tpl := coalesce(c.template, case when th then f.invite_template_th else f.invite_template_en end,
      case when th then 'สวัสดี {name} เชิญคุณลงบริการบน lelelolo ให้ลูกค้าใกล้ๆ ค้นหาและจองคุณ สมัครฟรี: {link}' else 'Hi {name}, you are invited to put your services on lelelolo, where customers nearby find and book you. Join free: {link}' end);
    body := replace(replace(tpl, '{name}', nm), '{link}', link);
    if position(link in body) = 0 then body := body || ' ' || link; end if;
  elsif p_step = 'reminder' then
    body := case when th then 'สวัสดี ' || nm || ' เตือนความจำ: ลูกค้าใกล้ๆ กำลังมองหาผู้ให้บริการอย่างคุณบน lelelolo สมัครฟรี: ' || link
      else 'Hi ' || nm || ', a reminder: customers nearby are looking for providers like you on lelelolo. Join free: ' || link end;
  elsif p_step = 'nudge' then
    body := case when th then 'สวัสดี ' || nm || ' ร้านของคุณบน lelelolo เกือบพร้อมแล้ว เปิดแอปเพื่อเพิ่มรูป บริการ และเวลาทำการ ลูกค้าจะได้พบคุณ: ' || link
      else 'Hi ' || nm || ', your lelelolo shop is almost ready. Open the app to add your photo, services and hours so customers can find you: ' || link end;
  elsif p_step = 'live' then
    body := case when th then 'สวัสดี ' || nm || ' ร้านของคุณบน lelelolo เปิดแล้ว ลูกค้าใกล้ๆ ค้นหาและจองคุณได้แล้ว'
      else 'Hi ' || nm || ', your lelelolo shop is live. Customers nearby can now find and book you.' end;
  else
    body := case when th then 'เคล็ดลับ: เปิดสถานะออนไลน์ในเวลาทำงานและตอบคำขอให้เร็ว ผู้ให้บริการส่วนใหญ่ได้งานแรกด้วยวิธีนี้'
      else 'Tip: switch the app to Online during your working hours and answer requests quickly. That is how most providers win their first job.' end;
  end if;
  return body || E'\n' || case when th then 'หยุดรับข้อความ: ' else 'Stop these messages: ' end || link;
end $$;
revoke all on function app.campaign_body(uuid, text) from public, anon, authenticated;

-- Puts one message in the queue, or records why it was not queued (campaign stopped, person opted out, message limit). Once per person and step.
create function app.queue_campaign_message(p_recipient uuid, p_step text, p_due timestamptz) returns void language plpgsql security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; s campaign_settings; reason text; n integer;
begin
  select * into r from invite_recipients where id = p_recipient;
  if r.id is null then return; end if;
  select * into c from invite_campaigns where id = r.campaign_id;
  if c.channel = 'poster' then return; end if;
  if exists (select 1 from campaign_messages where recipient_id = p_recipient and step = p_step) then return; end if;
  select * into s from campaign_settings;
  if c.status = 'stopped' then reason := 'campaign stopped';
  elsif r.opted_out_at is not null or exists (select 1 from do_not_contact where contact = r.contact) then reason := 'opted out';
  else
    select count(*) into n from campaign_messages m where m.contact = r.contact and m.status in ('queued', 'sent') and m.created_at > now() - interval '30 days';
    if n >= s.cap_per_30_days then reason := 'message limit'; end if;
  end if;
  insert into campaign_messages (recipient_id, campaign_id, franchise_id, step, channel, contact, body, due_at, status, skip_reason)
  values (r.id, c.id, c.franchise_id, p_step, c.channel, r.contact, app.campaign_body(r.id, p_step), p_due, case when reason is null then 'queued' else 'skipped' end, reason);
end $$;
revoke all on function app.queue_campaign_message(uuid, text, timestamptz) from public, anon, authenticated;

-- ===== Staff =====
create function public.create_campaign(p_franchise uuid, p_name text, p_channel text, p_language text, p_template text, p_send_at timestamptz) returns uuid
language plpgsql security definer set search_path = public as $$
declare id uuid; nm text := btrim(coalesce(p_name, '')); tpl text := nullif(btrim(coalesce(p_template, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from franchises where franchises.id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if not app.campaign_staff(p_franchise) then raise exception 'not allowed'; end if;
  if char_length(nm) not between 1 and 80 then raise exception 'campaign name is missing or too long'; end if;
  if p_channel not in ('sms', 'line', 'email') then raise exception 'channel is not allowed'; end if;
  if p_language not in ('en', 'th') then raise exception 'language is not allowed'; end if;
  if tpl is not null and char_length(tpl) > 400 then raise exception 'invite message is too long'; end if;
  insert into invite_campaigns (franchise_id, name, channel, language, template, send_at, created_by)
  values (p_franchise, nm, p_channel, p_language, tpl, coalesce(p_send_at, now()), auth.uid()) returning invite_campaigns.id into id;
  return id;
end $$;

create function public.add_campaign_recipients(p_campaign uuid, p_rows jsonb, p_consent_source text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare c invite_campaigns; e jsonb; consent text := btrim(coalesce(p_consent_source, '')); v_contact text; nm text; rid uuid;
  added integer := 0; invalid integer := 0; blocked integer := 0; dup integer := 0; capped integer := 0; msg_status text;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into c from invite_campaigns where invite_campaigns.id = p_campaign;
  if c.id is null then raise exception 'campaign not found'; end if;
  if not app.campaign_staff(c.franchise_id) then raise exception 'not allowed'; end if;
  if c.status <> 'active' or c.channel = 'poster' then raise exception 'campaign is closed'; end if;
  if char_length(consent) not between 3 and 100 then raise exception 'say where these people agreed to be contacted'; end if;
  if p_rows is null or jsonb_typeof(p_rows) <> 'array' then raise exception 'the list of people is not valid'; end if;
  if jsonb_array_length(p_rows) > 500 then raise exception 'too many people at once (500 at most)'; end if;
  if (select count(*) from invite_recipients where campaign_id = c.id) + jsonb_array_length(p_rows) > 5000 then raise exception 'a campaign can have 5000 people at most'; end if;
  for e in select value from jsonb_array_elements(p_rows) loop
    if jsonb_typeof(e) <> 'object' then invalid := invalid + 1; continue; end if;
    v_contact := app.normalize_contact(c.channel, e ->> 'contact');
    nm := left(btrim(coalesce(e ->> 'name', '')), 80);
    if v_contact is null then invalid := invalid + 1; continue; end if;
    if exists (select 1 from do_not_contact where do_not_contact.contact = v_contact) then blocked := blocked + 1; continue; end if;
    if exists (select 1 from invite_recipients where campaign_id = c.id and invite_recipients.contact = v_contact) then dup := dup + 1; continue; end if;
    insert into invite_recipients (campaign_id, franchise_id, name, contact, consent_source) values (c.id, c.franchise_id, nm, v_contact, consent) returning id into rid;
    perform app.queue_campaign_message(rid, 'invite', c.send_at);
    select status into msg_status from campaign_messages where recipient_id = rid and step = 'invite';
    if msg_status = 'skipped' then capped := capped + 1; else added := added + 1; end if;
  end loop;
  return jsonb_build_object('added', added, 'invalid', invalid, 'opted_out', blocked, 'duplicate', dup, 'over_limit', capped);
end $$;

create function public.stop_campaign(p_campaign uuid) returns void language plpgsql security definer set search_path = public as $$
declare c invite_campaigns;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into c from invite_campaigns where invite_campaigns.id = p_campaign;
  if c.id is null then raise exception 'campaign not found'; end if;
  if not app.campaign_staff(c.franchise_id) then raise exception 'not allowed'; end if;
  update invite_campaigns set status = 'stopped' where invite_campaigns.id = c.id;
  update campaign_messages set status = 'skipped', skip_reason = 'campaign stopped' where campaign_id = c.id and status = 'queued';
end $$;

-- Staff mark messages as sent after sending them (by hand for now). A message whose person has opted out since is skipped, never marked sent.
create function public.mark_messages_sent(p_ids uuid[]) returns integer language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update campaign_messages m set status = 'skipped', skip_reason = 'opted out'
  where m.id = any(p_ids) and m.status = 'queued' and app.campaign_staff(m.franchise_id)
    and (exists (select 1 from do_not_contact d where d.contact = m.contact) or exists (select 1 from invite_recipients r where r.id = m.recipient_id and r.opted_out_at is not null));
  with sent as (
    update campaign_messages m set status = 'sent', sent_at = now()
    where m.id = any(p_ids) and m.status = 'queued' and m.due_at <= now() and app.campaign_staff(m.franchise_id) returning m.recipient_id, m.step
  ), inv as (
    update invite_recipients r set invited_at = now() from sent where sent.step = 'invite' and r.id = sent.recipient_id and r.invited_at is null returning r.id
  )
  select count(*) into n from sent;
  return n;
end $$;

create function public.add_do_not_contact(p_contact text) returns void language plpgsql security definer set search_path = public as $$
declare c text;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not (app.is_master() or exists (select 1 from profiles where id = auth.uid() and role = 'franchise')) then raise exception 'not allowed'; end if;
  c := coalesce(app.normalize_contact('sms', p_contact), app.normalize_contact('email', p_contact), app.normalize_contact('line', p_contact));
  if c is null then raise exception 'contact looks wrong'; end if;
  insert into do_not_contact (contact, source) values (c, 'added by staff') on conflict do nothing;
  update campaign_messages set status = 'skipped', skip_reason = 'opted out' where contact = c and status = 'queued';
end $$;

create function public.create_poster(p_franchise uuid, p_label text) returns text language plpgsql security definer set search_path = public as $$
declare cid uuid; t text := substr(replace(gen_random_uuid()::text, '-', ''), 1, 16); lbl text := btrim(coalesce(p_label, ''));
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from franchises where franchises.id = p_franchise and not is_master) then raise exception 'franchise not found'; end if;
  if not app.campaign_staff(p_franchise) then raise exception 'not allowed'; end if;
  if char_length(lbl) not between 1 and 80 then raise exception 'poster name is missing or too long'; end if;
  insert into invite_campaigns (franchise_id, name, channel, language, created_by) values (p_franchise, lbl, 'poster', 'th', auth.uid()) returning id into cid;
  insert into invite_recipients (campaign_id, franchise_id, name, contact, consent_source, token) values (cid, p_franchise, lbl, 'poster:' || t, 'public poster', t);
  return t;
end $$;

create function public.campaign_funnel(p_campaign uuid) returns jsonb language plpgsql stable security definer set search_path = public as $$
declare c invite_campaigns;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select * into c from invite_campaigns where invite_campaigns.id = p_campaign;
  if c.id is null then raise exception 'campaign not found'; end if;
  if not app.campaign_staff(c.franchise_id) then raise exception 'not allowed'; end if;
  return (select jsonb_build_object(
    'people', count(*) filter (where r.contact not like 'poster:%'),
    'invited', count(*) filter (where r.invited_at is not null),
    'opened', count(*) filter (where r.opened_at is not null and r.contact not like 'poster:%'),
    'scans', coalesce(sum(r.open_count) filter (where r.contact like 'poster:%' and r.user_id is null), 0),
    'signed_up', count(*) filter (where r.signed_up_at is not null),
    'approved', count(*) filter (where r.approved_at is not null),
    'first_job', count(*) filter (where r.first_job_at is not null),
    'active_30_days', count(*) filter (where r.active30_at is not null),
    'opted_out', count(*) filter (where r.opted_out_at is not null),
    'waiting', (select count(*) from campaign_messages m where m.campaign_id = c.id and m.status = 'queued'))
    from invite_recipients r where r.campaign_id = c.id);
end $$;

-- ===== Master =====
create function public.set_campaign_settings(p_link_base text, p_cap integer, p_reminder_days integer, p_nudge_days integer) returns void
language plpgsql security definer set search_path = public as $$
declare base text := regexp_replace(btrim(coalesce(p_link_base, '')), '/+$', '');
begin
  if not app.is_master() then raise exception 'not allowed'; end if;
  if base !~ '^https?://[^[:space:]/]+[^[:space:]]*$' or char_length(base) > 200 then raise exception 'web address for invite links is not valid'; end if;
  if p_cap not between 1 and 20 or p_reminder_days not between 1 and 30 or p_nudge_days not between 1 and 30 then raise exception 'campaign numbers out of range'; end if;
  update campaign_settings set link_base = base, cap_per_30_days = p_cap, reminder_after_days = p_reminder_days, nudge_after_days = p_nudge_days;
end $$;

-- ===== The person who got the link (no sign-in needed to open it or to stop) =====
create function public.open_invite(p_token text) returns jsonb language plpgsql security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; f franchises;
begin
  if p_token is null or p_token !~ '^[0-9a-f]{16}$' then return jsonb_build_object('valid', false); end if;
  select * into r from invite_recipients where token = p_token;
  if r.id is null then return jsonb_build_object('valid', false); end if;
  select * into c from invite_campaigns where id = r.campaign_id;
  select * into f from franchises where id = c.franchise_id;
  update invite_recipients set open_count = open_count + 1, opened_at = coalesce(opened_at, now()) where id = r.id;
  return jsonb_build_object('valid', true, 'language', c.language, 'brand', case when f.plan = 'white_label' then f.display_name end, 'opted_out', r.opted_out_at is not null);
end $$;

create function public.opt_out_invite(p_token text) returns void language plpgsql security definer set search_path = public as $$
declare r invite_recipients;
begin
  if p_token is null or p_token !~ '^[0-9a-f]{16}$' then return; end if;
  select * into r from invite_recipients where token = p_token;
  if r.id is null or r.contact like 'poster:%' then return; end if;
  update invite_recipients set opted_out_at = coalesce(opted_out_at, now()) where id = r.id;
  insert into do_not_contact (contact, source) values (r.contact, 'stop link') on conflict do nothing;
  update campaign_messages set status = 'skipped', skip_reason = 'opted out' where contact = r.contact and status = 'queued';
end $$;

-- A provider opened the invite in the partner app and signed in: the sign-up step of the funnel. The first invite wins. A poster can be claimed by many people.
create function public.claim_invite(p_token text) returns void language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); r invite_recipients; c invite_campaigns; approved boolean;
begin
  if caller is null then raise exception 'sign in first'; end if;
  if not exists (select 1 from vendors where id = caller) then raise exception 'only providers can use an invite'; end if;
  if p_token is null or p_token !~ '^[0-9a-f]{16}$' then raise exception 'invite not found'; end if;
  select * into r from invite_recipients where token = p_token;
  if r.id is null then raise exception 'invite not found'; end if;
  if exists (select 1 from invite_recipients where user_id = caller) then return; end if;
  select * into c from invite_campaigns where id = r.campaign_id;
  select vendors.approved into approved from vendors where id = caller;
  if c.channel = 'poster' then
    insert into invite_recipients (campaign_id, franchise_id, name, contact, consent_source, user_id, signed_up_at, opened_at, approved_at)
    values (c.id, c.franchise_id, r.name, 'poster:' || caller::text, 'public poster', caller, now(), now(), case when approved then now() end);
  elsif r.user_id is not null then
    raise exception 'invite already used';
  else
    update invite_recipients set user_id = caller, signed_up_at = now(), opened_at = coalesce(opened_at, now()), approved_at = case when approved then now() end where id = r.id;
  end if;
end $$;

-- ===== Funnel events and follow-ups =====
create function app.campaign_on_approved() returns trigger language plpgsql security definer set search_path = public as $$
declare r record;
begin
  if new.approved and not old.approved then
    for r in update invite_recipients set approved_at = now() where user_id = new.id and approved_at is null returning id loop
      perform app.queue_campaign_message(r.id, 'live', now());
      perform app.queue_campaign_message(r.id, 'tip', now() + interval '1 day');
    end loop;
  end if;
  return null;
end $$;
revoke all on function app.campaign_on_approved() from public, anon, authenticated;
create trigger vendors_campaign_approved after update of approved on vendors for each row execute function app.campaign_on_approved();

create function app.campaign_on_job_done() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'done' and old.status <> 'done' then
    update invite_recipients set first_job_at = now() where user_id = new.vendor_id and first_job_at is null;
  end if;
  return null;
end $$;
revoke all on function app.campaign_on_job_done() from public, anon, authenticated;
create trigger orders_campaign_first_job after update of status on orders for each row execute function app.campaign_on_job_done();

-- Once a minute: reminder after the invite was sent and nothing happened, a nudge to finish the shop, and the "still active after 30 days" mark.
create function app.sweep_campaigns() returns integer language plpgsql security definer set search_path = public as $$
declare s campaign_settings; r record; before_count integer; after_count integer;
begin
  select * into s from campaign_settings;
  select count(*) into before_count from campaign_messages;
  for r in
    select rec.id from invite_recipients rec join invite_campaigns c on c.id = rec.campaign_id
    join campaign_messages m on m.recipient_id = rec.id and m.step = 'invite' and m.status = 'sent'
    where c.status = 'active' and c.channel <> 'poster' and rec.signed_up_at is null and rec.opted_out_at is null and m.sent_at <= now() - make_interval(days => s.reminder_after_days)
  loop perform app.queue_campaign_message(r.id, 'reminder', now()); end loop;
  for r in
    select rec.id from invite_recipients rec join invite_campaigns c on c.id = rec.campaign_id
    where c.status = 'active' and c.channel <> 'poster' and rec.user_id is not null and rec.approved_at is null and rec.opted_out_at is null and rec.signed_up_at <= now() - make_interval(days => s.nudge_after_days)
  loop perform app.queue_campaign_message(r.id, 'nudge', now()); end loop;
  update invite_recipients rec set active30_at = now()
  where rec.active30_at is null and rec.approved_at is not null and rec.approved_at <= now() - interval '30 days'
    and exists (select 1 from orders o where o.vendor_id = rec.user_id and o.status = 'done' and o.created_at >= now() - interval '30 days');
  select count(*) into after_count from campaign_messages;
  return after_count - before_count;
end $$;
revoke all on function app.sweep_campaigns() from public, anon, authenticated;


-- ===== Grants =====
revoke all on function public.create_campaign(uuid, text, text, text, text, timestamptz) from public, anon;
revoke all on function public.add_campaign_recipients(uuid, jsonb, text) from public, anon;
revoke all on function public.stop_campaign(uuid) from public, anon;
revoke all on function public.mark_messages_sent(uuid[]) from public, anon;
revoke all on function public.add_do_not_contact(text) from public, anon;
revoke all on function public.create_poster(uuid, text) from public, anon;
revoke all on function public.campaign_funnel(uuid) from public, anon;
revoke all on function public.set_campaign_settings(text, integer, integer, integer) from public, anon;
revoke all on function public.claim_invite(text) from public, anon;
revoke all on function public.open_invite(text) from public;
revoke all on function public.opt_out_invite(text) from public;
revoke all on function app.normalize_contact(text, text) from public, anon, authenticated;
grant execute on function public.create_campaign(uuid, text, text, text, text, timestamptz) to authenticated;
grant execute on function public.add_campaign_recipients(uuid, jsonb, text) to authenticated;
grant execute on function public.stop_campaign(uuid) to authenticated;
grant execute on function public.mark_messages_sent(uuid[]) to authenticated;
grant execute on function public.add_do_not_contact(text) to authenticated;
grant execute on function public.create_poster(uuid, text) to authenticated;
grant execute on function public.campaign_funnel(uuid) to authenticated;
grant execute on function public.set_campaign_settings(text, integer, integer, integer) to authenticated;
grant execute on function public.claim_invite(text) to authenticated;
grant execute on function public.open_invite(text) to anon, authenticated;
grant execute on function public.opt_out_invite(text) to anon, authenticated;
