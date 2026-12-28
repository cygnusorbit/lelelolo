-- Step 5e-4 (IRREVERSIBLE): drop the Thai copies on notifications and push_outbox.
-- Thai now comes from message templates (messageKey) or from the notice's translations (noticeId), like every other language.
-- Needs 0103 and 0104 first (they make every sender use queue_message).

-- queue_push without the Thai arguments.
drop function if exists app.queue_push(uuid, text, text, text, text, jsonb);
create function app.queue_push(p_user uuid, p_title text, p_body text, p_data jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare v_kind text; v_on boolean;
begin
  v_kind := case when p_data->>'kind' in ('orders', 'chat', 'alerts', 'promotions') then p_data->>'kind'
                 when p_data ? 'conversationId' then 'chat' else 'orders' end;
  insert into notifications (user_id, kind, title, body, data) values (p_user, v_kind, p_title, p_body, p_data);
  select case v_kind when 'chat' then coalesce(p.chat, true) when 'alerts' then coalesce(p.alerts, true) when 'promotions' then coalesce(p.promotions, true) else coalesce(p.orders, true) end
    into v_on from (select 1) x left join notification_prefs p on p.user_id = p_user;
  if coalesce(v_on, true) and exists (select 1 from device_push_tokens where user_id = p_user) then
    insert into push_outbox (user_id, title, body, data) values (p_user, p_title, p_body, p_data);
  end if;
end $$;
revoke all on function app.queue_push(uuid, text, text, jsonb) from public;

-- queue_message stores English only; each language is rendered from the template when it is read or pushed.
create or replace function app.queue_message(p_user uuid, p_key text, p_params jsonb default '{}'::jsonb, p_data jsonb default '{}'::jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare e record;
begin
  select r.title, r.body into e from app.render_message(p_key, 'en', p_params) r;
  if not found then raise exception 'unknown message %', p_key; end if;
  perform app.queue_push(p_user, e.title, e.body,
    coalesce(p_data, '{}'::jsonb) || jsonb_build_object('messageKey', p_key, 'messageParams', coalesce(p_params, '{}'::jsonb)));
end $$;

-- raise_sos: same as 0103 (including the assigned-driver rule from 0052), without the Thai copy.
create or replace function public.raise_sos(p_order uuid, p_lat double precision, p_lng double precision) returns uuid
language plpgsql security definer set search_path = public as $$
declare v_id uuid; v_fid uuid; v_lat double precision; v_lng double precision; e record;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  if p_order is not null and not exists (select 1 from orders where id = p_order and (customer_id = auth.uid() or vendor_id = auth.uid() or (assigned_driver = auth.uid() and app.drives(vendor_id, auth.uid())))) then
    raise exception 'order not found';
  end if;
  if p_lat is not null and p_lng is not null and p_lat between -90 and 90 and p_lng between -180 and 180 then v_lat := p_lat; v_lng := p_lng; end if;
  select id into v_id from sos_alerts where user_id = auth.uid() and status = 'open' and created_at > now() - interval '10 minutes' order by created_at desc limit 1;
  if v_id is not null then
    update sos_alerts set lat = coalesce(v_lat, lat), lng = coalesce(v_lng, lng), order_id = coalesce(p_order, order_id) where id = v_id;
    return v_id;
  end if;
  select coalesce((select franchise_id from orders where id = p_order), franchise_id) into v_fid from profiles where id = auth.uid();
  insert into sos_alerts (user_id, franchise_id, order_id, lat, lng) values (auth.uid(), v_fid, p_order, v_lat, v_lng) returning id into v_id;
  select r.title, r.body into e from app.render_message('sos.alert', 'en', '{}'::jsonb) r;
  insert into notifications (user_id, kind, title, body, data)
    select p.id, 'alerts', e.title, e.body, jsonb_build_object('sosId', v_id, 'messageKey', 'sos.alert', 'messageParams', '{}'::jsonb)
    from profiles p where p.role = 'master' or (p.role = 'franchise' and p.franchise_id is not distinct from v_fid and v_fid is not null);
  return v_id;
end $$;

-- send_notice keeps its two Thai arguments so old callers still work, but ignores them: a notice's Thai is saved as a translation (noticeId).
create or replace function public.send_notice(p_franchise uuid, p_title_en text, p_body_en text, p_title_th text default null, p_body_th text default null) returns integer
language plpgsql security definer set search_path = public as $$
declare u uuid := auth.uid(); n integer; nid uuid;
begin
  if u is null then raise exception 'sign in first'; end if;
  if p_franchise is null then
    if not app.is_master() then raise exception 'only the master account can send to everyone'; end if;
  elsif not (app.is_master() or app.is_staff_of(p_franchise)) then raise exception 'you cannot send for this franchise'; end if;
  if btrim(coalesce(p_title_en, '')) = '' then raise exception 'write the title in English'; end if;
  if (select count(*) from notices where franchise_id is not distinct from p_franchise and created_at > now() - interval '1 day') >= 3 then raise exception 'at most 3 notices a day for each audience'; end if;
  insert into notices (franchise_id, title_en, body_en, sent_by) values (p_franchise, btrim(p_title_en), btrim(coalesce(p_body_en, '')), u) returning id into nid;
  insert into notifications (user_id, kind, title, body, data)
    select p.id, 'promotions', btrim(p_title_en), btrim(coalesce(p_body_en, '')), jsonb_build_object('noticeId', nid)
    from profiles p where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise);
  get diagnostics n = row_count;
  update notices set recipients = n where id = nid;
  insert into push_outbox (user_id, title, body, data)
    select t.user_id, btrim(p_title_en), btrim(coalesce(p_body_en, '')), jsonb_build_object('noticeId', nid)
    from (select distinct d.user_id from device_push_tokens d join profiles p on p.id = d.user_id where p.role = 'customer' and (p_franchise is null or p.franchise_id = p_franchise)) t
    left join notification_prefs np on np.user_id = t.user_id where coalesce(np.promotions, true);
  return n;
end $$;

-- The drop. Rows that carried a Thai copy but no template or notice id lose that Thai text (on TEST: one test notification).
alter table notifications drop column if exists title_th, drop column if exists body_th;
alter table push_outbox   drop column if exists title_th, drop column if exists body_th;
