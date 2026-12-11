-- 0013: platform basics (Phase 9). Notification centre and per-type settings, block and report, feedback and support inbox,
-- consent, personal-data export and an in-app account deletion request. Apps change these tables only through the functions below.
-- Not here: the actual removal of the sign-in account (needs the service key, done by an admin) and push for new report/feedback rows.

-- ===== Notification centre =====
create table notifications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  kind text not null check (kind in ('orders', 'chat', 'alerts', 'promotions')),
  title text not null, body text not null default '', title_th text, body_th text,
  data jsonb not null default '{}'::jsonb,
  read_at timestamptz,
  created_at timestamptz not null default now()
);
create index notifications_user_idx on notifications (user_id, created_at desc);

create table notification_prefs (
  user_id uuid primary key references profiles(id) on delete cascade,
  orders boolean not null default true,
  chat boolean not null default true,
  alerts boolean not null default true,
  promotions boolean not null default true
);

-- Every notification is kept in the centre. The phone push is sent only if the person has a token and has not switched that type off.
create or replace function app.queue_push(p_user uuid, p_title text, p_body text, p_title_th text, p_body_th text, p_data jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare v_kind text := case when p_data ? 'conversationId' then 'chat' else 'orders' end; v_on boolean;
begin
  insert into notifications (user_id, kind, title, body, title_th, body_th, data) values (p_user, v_kind, p_title, p_body, p_title_th, p_body_th, p_data);
  select case v_kind when 'chat' then coalesce(p.chat, true) else coalesce(p.orders, true) end into v_on from (select 1) x left join notification_prefs p on p.user_id = p_user;
  if coalesce(v_on, true) and exists (select 1 from device_push_tokens where user_id = p_user) then
    insert into push_outbox (user_id, title, body, title_th, body_th, data) values (p_user, p_title, p_body, p_title_th, p_body_th, p_data);
  end if;
end $$;
revoke all on function app.queue_push(uuid, text, text, text, text, jsonb) from public, anon, authenticated;

create function public.mark_notifications_read(p_ids uuid[] default null) returns integer
language plpgsql security definer set search_path = public as $$
declare n integer;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update notifications set read_at = now() where user_id = auth.uid() and read_at is null and (p_ids is null or id = any (p_ids));
  get diagnostics n = row_count;
  return n;
end $$;

create function public.set_notification_prefs(p_orders boolean, p_chat boolean, p_alerts boolean, p_promotions boolean) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  insert into notification_prefs (user_id, orders, chat, alerts, promotions) values (auth.uid(), coalesce(p_orders, true), coalesce(p_chat, true), coalesce(p_alerts, true), coalesce(p_promotions, true))
  on conflict (user_id) do update set orders = excluded.orders, chat = excluded.chat, alerts = excluded.alerts, promotions = excluded.promotions;
end $$;

-- ===== Blocking =====
create table user_blocks (
  blocker_id uuid not null references profiles(id) on delete cascade,
  blocked_id uuid not null references profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (blocker_id, blocked_id),
  check (blocker_id <> blocked_id)
);

create function public.block_user(p_user uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_user = auth.uid() then raise exception 'you cannot block yourself'; end if;
  if not exists (select 1 from profiles where id = p_user) then raise exception 'user not found'; end if;
  insert into user_blocks (blocker_id, blocked_id) values (auth.uid(), p_user) on conflict do nothing;
end $$;
create function public.unblock_user(p_user uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from user_blocks where blocker_id = auth.uid() and blocked_id = p_user;
end $$;

-- A blocked person (or the blocker) cannot send chat messages to the other.
create function app.check_message_block() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if exists (select 1 from conversation_members m join user_blocks b on (b.blocker_id = m.user_id and b.blocked_id = new.sender_id) or (b.blocker_id = new.sender_id and b.blocked_id = m.user_id)
             where m.conversation_id = new.conversation_id and m.user_id <> new.sender_id) then
    raise exception 'you cannot message this person';
  end if;
  return new;
end $$;
create trigger messages_block_check before insert on messages for each row execute function app.check_message_block();

-- ===== Reports about people, offers and chat messages (reviews have their own queue) =====
create table content_reports (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid references franchises(id),
  reporter_id uuid not null references profiles(id) on delete cascade,
  target_type text not null check (target_type in ('user', 'offer', 'message')),
  target_id uuid not null,
  reason text not null check (reason in ('spam', 'offensive', 'fake', 'unsafe', 'other')),
  note text check (note is null or char_length(note) <= 500),
  status text not null default 'open' check (status in ('open', 'actioned', 'dismissed')),
  created_at timestamptz not null default now(),
  resolved_by uuid references profiles(id), resolved_at timestamptz,
  unique (reporter_id, target_type, target_id)
);
create index content_reports_open_idx on content_reports (franchise_id, status, created_at);

create function public.report_content(p_type text, p_target uuid, p_reason text, p_note text default null) returns void
language plpgsql security definer set search_path = public as $$
declare v_f uuid; v_note text := nullif(btrim(coalesce(p_note, '')), '');
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_type not in ('user', 'offer', 'message') then raise exception 'unknown target'; end if;
  if p_reason not in ('spam', 'offensive', 'fake', 'unsafe', 'other') then raise exception 'unknown reason'; end if;
  if v_note is not null and char_length(v_note) > 500 then raise exception 'the note is too long'; end if;
  if (p_type = 'user' and not exists (select 1 from profiles where id = p_target))
     or (p_type = 'offer' and not exists (select 1 from offers where id = p_target))
     or (p_type = 'message' and not exists (select 1 from messages where id = p_target)) then raise exception 'target not found'; end if;
  if p_type = 'user' and p_target = auth.uid() then raise exception 'you cannot report yourself'; end if;
  select franchise_id into v_f from profiles where id = auth.uid();
  insert into content_reports (franchise_id, reporter_id, target_type, target_id, reason, note) values (v_f, auth.uid(), p_type, p_target, p_reason, v_note)
  on conflict (reporter_id, target_type, target_id) do nothing;
end $$;

create function public.resolve_content_report(p_report uuid, p_action text) returns void
language plpgsql security definer set search_path = public as $$
declare r content_reports%rowtype;
begin
  select * into r from content_reports where id = p_report;
  if r.id is null then raise exception 'report not found'; end if;
  if not (app.is_master() or (app.is_staff_of(r.franchise_id))) then raise exception 'not allowed'; end if;
  if p_action not in ('actioned', 'dismissed') then raise exception 'unknown action'; end if;
  update content_reports set status = p_action, resolved_by = auth.uid(), resolved_at = now() where id = p_report;
end $$;

-- ===== Feedback and support inbox =====
create table feedback_messages (
  id uuid primary key default gen_random_uuid(),
  franchise_id uuid references franchises(id),
  user_id uuid not null references profiles(id) on delete cascade,
  kind text not null check (kind in ('feedback', 'support')),
  message text not null check (char_length(message) between 1 and 2000),
  screen text check (screen is null or char_length(screen) <= 60),
  app text check (app is null or app in ('customer', 'vendor')),
  status text not null default 'open' check (status in ('open', 'closed')),
  created_at timestamptz not null default now()
);
create index feedback_open_idx on feedback_messages (franchise_id, status, created_at);

create function public.send_feedback(p_kind text, p_message text, p_screen text default null, p_app text default null) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_msg text := btrim(coalesce(p_message, '')); v_f uuid; v_id uuid;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_kind not in ('feedback', 'support') then raise exception 'unknown kind'; end if;
  if v_msg = '' then raise exception 'the message is empty'; end if;
  if char_length(v_msg) > 2000 then raise exception 'the message is too long'; end if;
  if (select count(*) from feedback_messages where user_id = auth.uid() and created_at > now() - interval '1 hour') >= 10 then raise exception 'too many messages, try again later'; end if;
  select franchise_id into v_f from profiles where id = auth.uid();
  insert into feedback_messages (franchise_id, user_id, kind, message, screen, app) values (v_f, auth.uid(), p_kind, v_msg, left(p_screen, 60), p_app) returning id into v_id;
  return v_id;
end $$;

create function public.close_feedback(p_id uuid) returns void
language plpgsql security definer set search_path = public as $$
declare f feedback_messages%rowtype;
begin
  select * into f from feedback_messages where id = p_id;
  if f.id is null then raise exception 'message not found'; end if;
  if not (app.is_master() or app.is_staff_of(f.franchise_id)) then raise exception 'not allowed'; end if;
  update feedback_messages set status = 'closed' where id = p_id;
end $$;

-- ===== Consent, personal data and account deletion =====
create table user_consents (
  user_id uuid primary key references profiles(id) on delete cascade,
  analytics boolean not null default false,
  terms_accepted_at timestamptz,
  updated_at timestamptz not null default now()
);
create function public.set_consents(p_analytics boolean, p_accept_terms boolean default false) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  insert into user_consents (user_id, analytics, terms_accepted_at) values (auth.uid(), coalesce(p_analytics, false), case when p_accept_terms then now() end)
  on conflict (user_id) do update set analytics = coalesce(p_analytics, false), updated_at = now(),
    terms_accepted_at = case when p_accept_terms then coalesce(user_consents.terms_accepted_at, now()) else user_consents.terms_accepted_at end;
end $$;

create table deletion_requests (
  user_id uuid primary key references profiles(id) on delete cascade,
  requested_at timestamptz not null default now(),
  status text not null default 'requested' check (status in ('requested', 'done', 'cancelled')),
  handled_at timestamptz
);
create function public.request_account_deletion() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  insert into deletion_requests (user_id) values (auth.uid())
  on conflict (user_id) do update set status = 'requested', requested_at = now(), handled_at = null;
  -- The shop disappears from the map straight away; the admin finishes the removal.
  update vendors set online = false, published = false where id = auth.uid();
end $$;
create function public.cancel_account_deletion() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update deletion_requests set status = 'cancelled', handled_at = now() where user_id = auth.uid() and status = 'requested';
end $$;

-- Everything the person can already see about themselves, in one piece (PDPA). Never includes other people's data or exact locations.
create function public.export_my_data() returns jsonb
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid();
begin
  if u is null then raise exception 'sign in first'; end if;
  return jsonb_build_object(
    'exported_at', now(),
    'profile', (select to_jsonb(p) - 'franchise_id' from profiles p where p.id = u),
    'orders', coalesce((select jsonb_agg(jsonb_build_object('id', o.id, 'status', o.status, 'locked_price_minor', o.locked_price_minor, 'created_at', o.created_at) order by o.created_at) from orders o where o.customer_id = u or o.vendor_id = u), '[]'::jsonb),
    'reviews_written', coalesce((select jsonb_agg(jsonb_build_object('id', r.id, 'rating', r.rating, 'body', r.body, 'created_at', r.created_at) order by r.created_at) from reviews r where r.customer_id = u), '[]'::jsonb),
    'messages_sent', coalesce((select jsonb_agg(jsonb_build_object('id', m.id, 'body', m.body, 'created_at', m.created_at) order by m.created_at) from messages m where m.sender_id = u), '[]'::jsonb),
    'feedback', coalesce((select jsonb_agg(jsonb_build_object('kind', f.kind, 'message', f.message, 'created_at', f.created_at) order by f.created_at) from feedback_messages f where f.user_id = u), '[]'::jsonb),
    'blocked_people', (select count(*) from user_blocks where blocker_id = u),
    'consents', (select to_jsonb(c) - 'user_id' from user_consents c where c.user_id = u),
    'coins', coalesce((select sum(amount) from token_ledger where user_id = u), 0)
  );
end $$;

-- ===== Who can read what; writes only through the functions =====
alter table notifications enable row level security;
alter table notification_prefs enable row level security;
alter table user_blocks enable row level security;
alter table content_reports enable row level security;
alter table feedback_messages enable row level security;
alter table user_consents enable row level security;
alter table deletion_requests enable row level security;

create policy notifications_own on notifications for select to authenticated using (user_id = auth.uid());
create policy notification_prefs_own on notification_prefs for select to authenticated using (user_id = auth.uid());
create policy user_blocks_own on user_blocks for select to authenticated using (blocker_id = auth.uid());
create policy content_reports_read on content_reports for select to authenticated using (reporter_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy feedback_read on feedback_messages for select to authenticated using (user_id = auth.uid() or app.is_master() or app.is_staff_of(franchise_id));
create policy user_consents_own on user_consents for select to authenticated using (user_id = auth.uid());
create policy deletion_requests_read on deletion_requests for select to authenticated using (user_id = auth.uid() or app.is_master());

grant select on notifications, notification_prefs, user_blocks, content_reports, feedback_messages, user_consents, deletion_requests to authenticated;

revoke all on function public.mark_notifications_read(uuid[]) from public, anon;
revoke all on function public.set_notification_prefs(boolean, boolean, boolean, boolean) from public, anon;
revoke all on function public.block_user(uuid) from public, anon;
revoke all on function public.unblock_user(uuid) from public, anon;
revoke all on function public.report_content(text, uuid, text, text) from public, anon;
revoke all on function public.resolve_content_report(uuid, text) from public, anon;
revoke all on function public.send_feedback(text, text, text, text) from public, anon;
revoke all on function public.close_feedback(uuid) from public, anon;
revoke all on function public.set_consents(boolean, boolean) from public, anon;
revoke all on function public.request_account_deletion() from public, anon;
revoke all on function public.cancel_account_deletion() from public, anon;
revoke all on function public.export_my_data() from public, anon;
grant execute on function public.mark_notifications_read(uuid[]) to authenticated;
grant execute on function public.set_notification_prefs(boolean, boolean, boolean, boolean) to authenticated;
grant execute on function public.block_user(uuid) to authenticated;
grant execute on function public.unblock_user(uuid) to authenticated;
grant execute on function public.report_content(text, uuid, text, text) to authenticated;
grant execute on function public.resolve_content_report(uuid, text) to authenticated;
grant execute on function public.send_feedback(text, text, text, text) to authenticated;
grant execute on function public.close_feedback(uuid) to authenticated;
grant execute on function public.set_consents(boolean, boolean) to authenticated;
grant execute on function public.request_account_deletion() to authenticated;
grant execute on function public.cancel_account_deletion() to authenticated;
grant execute on function public.export_my_data() to authenticated;
