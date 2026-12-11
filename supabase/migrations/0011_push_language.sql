-- 0011: notification language. Each phone saves its language (en or th) when it registers; every queued notification carries English and Thai text and
-- the send-push function picks the one that matches each phone. Same rule as 0009: no chat text, prices or locations in any notification.
alter table device_push_tokens add column locale text not null default 'en' check (locale in ('en', 'th'));
alter table push_outbox add column title_th text, add column body_th text;

-- The old 3-argument function is replaced (not overloaded) so the app's call is never ambiguous.
drop function public.register_push_token(text, text, text);
create function public.register_push_token(p_token text, p_platform text, p_app text, p_locale text default 'en') returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_token is null or p_token !~ '^(Expo|Exponent)PushToken\[.+\]$' then raise exception 'not an Expo push token'; end if;
  insert into device_push_tokens (user_id, token, platform, app, locale)
  values (auth.uid(), p_token, p_platform, p_app, case when p_locale = 'th' then 'th' else 'en' end)
  on conflict (token) do update set user_id = auth.uid(), platform = excluded.platform, app = excluded.app, locale = excluded.locale, last_seen_at = now();
end $$;
revoke all on function public.register_push_token(text, text, text, text) from public, anon;
grant execute on function public.register_push_token(text, text, text, text) to authenticated;

-- Queue one notification with both languages.
drop function app.queue_push(uuid, text, text, jsonb);
create function app.queue_push(p_user uuid, p_title text, p_body text, p_title_th text, p_body_th text, p_data jsonb) returns void
language sql security definer set search_path = public as $$
  insert into push_outbox (user_id, title, body, title_th, body_th, data)
  select p_user, p_title, p_body, p_title_th, p_body_th, p_data
  where exists (select 1 from device_push_tokens where user_id = p_user)
$$;
revoke all on function app.queue_push(uuid, text, text, text, text, jsonb) from public, anon, authenticated;

create or replace function app.push_on_order_insert() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'requested' then
    perform app.queue_push(new.vendor_id, 'New order request', 'A customer booked you. Open the app to accept.', 'มีคำสั่งจองใหม่', 'ลูกค้าจองคุณ เปิดแอปเพื่อรับงาน', jsonb_build_object('orderId', new.id));
  elsif new.status = 'accepted' then
    perform app.queue_push(new.vendor_id, 'Your offer was chosen', 'Open the app to start the job.', 'ลูกค้าเลือกข้อเสนอของคุณ', 'เปิดแอปเพื่อเริ่มงาน', jsonb_build_object('orderId', new.id));
  end if;
  return null;
end $$;

create or replace function app.push_on_order_status() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.status is not distinct from old.status then return null; end if;
  if new.status = 'accepted' then perform app.queue_push(new.customer_id, 'Order accepted', 'Your provider accepted your order.', 'ผู้ให้บริการรับคำสั่งแล้ว', 'ผู้ให้บริการของคุณรับคำสั่งซื้อแล้ว', d);
  elsif new.status = 'on_the_way' then perform app.queue_push(new.customer_id, 'Your provider is on the way', 'Open the app to follow the arrival.', 'ผู้ให้บริการกำลังเดินทางมา', 'เปิดแอปเพื่อติดตามการเดินทาง', d);
  elsif new.status = 'arrived' then perform app.queue_push(new.customer_id, 'Your provider has arrived', '', 'ผู้ให้บริการมาถึงแล้ว', '', d);
  elsif new.status = 'done' then perform app.queue_push(new.customer_id, 'Work is done', 'Open the app to see the proof photos.', 'งานเสร็จแล้ว', 'เปิดแอปเพื่อดูรูปหลักฐาน', d);
  elsif new.status = 'cancelled' then
    if auth.uid() is distinct from new.customer_id then perform app.queue_push(new.customer_id, 'Order cancelled', '', 'คำสั่งถูกยกเลิก', '', d); end if;
    if auth.uid() is distinct from new.vendor_id then perform app.queue_push(new.vendor_id, 'Order cancelled', '', 'คำสั่งถูกยกเลิก', '', d); end if;
  end if;
  return null;
end $$;

create or replace function app.push_on_message() returns trigger language plpgsql security definer set search_path = public as $$
declare m uuid; oid uuid;
begin
  select order_id into oid from conversations where id = new.conversation_id;
  for m in select user_id from conversation_members where conversation_id = new.conversation_id and user_id <> new.sender_id loop
    perform app.queue_push(m, 'New message', '', 'ข้อความใหม่', '', jsonb_build_object('conversationId', new.conversation_id, 'orderId', oid));
  end loop;
  return null;
end $$;

create or replace function app.push_on_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare cust uuid;
begin
  select customer_id into cust from service_requests where id = new.request_id;
  if cust is not null then perform app.queue_push(cust, 'New offer', 'A provider sent you a price. Open the app to compare.', 'มีข้อเสนอใหม่', 'ผู้ให้บริการส่งราคามาให้ เปิดแอปเพื่อเปรียบเทียบ', jsonb_build_object('requestId', new.request_id)); end if;
  return null;
end $$;
