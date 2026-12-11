-- 0009: push notification queue. Database triggers write one row per notification into push_outbox (only for people who have a
-- registered device); a database webhook on that table calls the send-push Edge Function, which sends it and removes dead tokens.
-- The webhook (and its secret) is set up per project, never in this file. The apps cannot read or write this table.
-- Texts are plain and short on purpose: no chat message text, no prices and no locations ever leave the database in a notification.
create table push_outbox (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  title text not null,
  body text not null default '',
  data jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
alter table push_outbox enable row level security; -- no policies: nobody signed in can read it
revoke all on push_outbox from anon, authenticated;

create function app.queue_push(p_user uuid, p_title text, p_body text, p_data jsonb) returns void
language sql security definer set search_path = public as $$
  insert into push_outbox (user_id, title, body, data)
  select p_user, p_title, p_body, p_data
  where exists (select 1 from device_push_tokens where user_id = p_user)
$$;
revoke all on function app.queue_push(uuid, text, text, jsonb) from public;

-- New order: tell the provider.
create function app.push_on_order_insert() returns trigger language plpgsql security definer set search_path = public as $$
begin
  if new.status = 'requested' then
    perform app.queue_push(new.vendor_id, 'New order request', 'A customer booked you. Open the app to accept.', jsonb_build_object('orderId', new.id));
  elsif new.status = 'accepted' then
    perform app.queue_push(new.vendor_id, 'Your offer was chosen', 'Open the app to start the job.', jsonb_build_object('orderId', new.id));
  end if;
  return null;
end $$;
create trigger orders_push_insert after insert on orders for each row execute function app.push_on_order_insert();

-- Status changes: tell the customer how the job is going; on cancel tell the other side (both when the caller is unknown).
create function app.push_on_order_status() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.status is not distinct from old.status then return null; end if;
  if new.status = 'accepted' then perform app.queue_push(new.customer_id, 'Order accepted', 'Your provider accepted your order.', d);
  elsif new.status = 'on_the_way' then perform app.queue_push(new.customer_id, 'Your provider is on the way', 'Open the app to follow the arrival.', d);
  elsif new.status = 'arrived' then perform app.queue_push(new.customer_id, 'Your provider has arrived', '', d);
  elsif new.status = 'done' then perform app.queue_push(new.customer_id, 'Work is done', 'Open the app to see the proof photos.', d);
  elsif new.status = 'cancelled' then
    if auth.uid() is distinct from new.customer_id then perform app.queue_push(new.customer_id, 'Order cancelled', '', d); end if;
    if auth.uid() is distinct from new.vendor_id then perform app.queue_push(new.vendor_id, 'Order cancelled', '', d); end if;
  end if;
  return null;
end $$;
create trigger orders_push_status after update of status on orders for each row execute function app.push_on_order_status();

-- New chat message: tell the other members. The message text is not included.
create function app.push_on_message() returns trigger language plpgsql security definer set search_path = public as $$
declare m uuid; oid uuid;
begin
  select order_id into oid from conversations where id = new.conversation_id;
  for m in select user_id from conversation_members where conversation_id = new.conversation_id and user_id <> new.sender_id loop
    perform app.queue_push(m, 'New message', '', jsonb_build_object('conversationId', new.conversation_id, 'orderId', oid));
  end loop;
  return null;
end $$;
create trigger messages_push after insert on messages for each row execute function app.push_on_message();

-- New offer on a request: tell the customer (no price in the notification).
create function app.push_on_offer() returns trigger language plpgsql security definer set search_path = public as $$
declare cust uuid;
begin
  select customer_id into cust from service_requests where id = new.request_id;
  if cust is not null then perform app.queue_push(cust, 'New offer', 'A provider sent you a price. Open the app to compare.', jsonb_build_object('requestId', new.request_id)); end if;
  return null;
end $$;
create trigger request_offers_push after insert on request_offers for each row execute function app.push_on_offer();
