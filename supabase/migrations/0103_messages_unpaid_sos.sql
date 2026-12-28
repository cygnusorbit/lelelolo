-- Step 5e-2b group 6: the unpaid-franchise sweep and the SOS alert use message templates.
-- Texts are copied word for word from the code they replace.
-- raise_sos is built on 0052 (assigned driver may attach the job), so TEST needs 0045-0052 before this runs there.

insert into message_templates (key, title_en, body_en) values
  ('franchise.unpaid_overdue', 'Your franchise plan is overdue', 'Please pay in Plan and billing. After {days} days your own branding and invitation campaigns pause.'),
  ('franchise.unpaid_extras_paused', 'Some franchise extras are paused', 'Your own branding and invitation campaigns are paused until the plan is paid. Customers and orders are not affected.'),
  ('franchise.unpaid_approvals_paused', 'Approving new providers is paused', 'Pay your plan in Plan and billing to approve new providers again. Existing providers and orders are not affected.'),
  ('sos.alert', 'SOS alert', 'Someone pressed SOS. Open Safety on the website.')
on conflict (key) do nothing;

insert into message_template_texts (key, language_code, title, body, source) values
  ('franchise.unpaid_overdue', 'th', 'ค่าแผนแฟรนไชส์ของคุณเกินกำหนด', 'โปรดชำระใน แผนและการเรียกเก็บเงิน หลังจาก {days} วัน แบรนด์ของคุณและแคมเปญเชิญจะถูกหยุดชั่วคราว', 'typed'),
  ('franchise.unpaid_extras_paused', 'th', 'ฟีเจอร์เสริมของแฟรนไชส์ถูกหยุดชั่วคราว', 'แบรนด์ของคุณและแคมเปญเชิญถูกหยุดจนกว่าจะชำระค่าแผน ลูกค้าและคำสั่งซื้อไม่ได้รับผลกระทบ', 'typed'),
  ('franchise.unpaid_approvals_paused', 'th', 'การอนุมัติผู้ให้บริการใหม่ถูกหยุดชั่วคราว', 'ชำระค่าแผนใน แผนและการเรียกเก็บเงิน เพื่ออนุมัติผู้ให้บริการใหม่อีกครั้ง ผู้ให้บริการและคำสั่งซื้อเดิมไม่ได้รับผลกระทบ', 'typed'),
  ('sos.alert', 'th', 'แจ้งเหตุฉุกเฉิน (SOS)', 'มีผู้กดปุ่ม SOS โปรดเปิดหน้า Safety บนเว็บไซต์', 'typed')
on conflict (key, language_code) do nothing;

create or replace function app.sweep_unpaid_franchises()
returns integer language plpgsql security definer set search_path to 'public' as $function$
declare f record; st integer; n integer := 0; staff uuid; r franchise_unpaid_rule%rowtype; msg text;
begin
  select * into r from franchise_unpaid_rule;
  delete from franchise_unpaid_state u where app.franchise_unpaid_stage(u.franchise_id) = 0;
  for f in select distinct franchise_id from billing_failures where franchise_id is not null and resolved_at is null loop
    st := app.franchise_unpaid_stage(f.franchise_id);
    if st = 0 then continue; end if;
    insert into franchise_unpaid_state (franchise_id, notified_stage) values (f.franchise_id, 1) on conflict do nothing;
    if st <= (select notified_stage from franchise_unpaid_state where franchise_id = f.franchise_id) then continue; end if;
    update franchise_unpaid_state set notified_stage = st where franchise_id = f.franchise_id;
    msg := case st when 2 then 'franchise.unpaid_overdue' when 3 then 'franchise.unpaid_extras_paused' else 'franchise.unpaid_approvals_paused' end;
    for staff in select id from profiles where role = 'franchise' and franchise_id = f.franchise_id loop
      perform app.queue_message(staff, msg, jsonb_build_object('days', r.limit_days), jsonb_build_object('kind', 'alerts'));
    end loop;
    n := n + 1;
  end loop;
  return n;
end $function$;

create or replace function public.raise_sos(p_order uuid, p_lat double precision, p_lng double precision)
returns uuid language plpgsql security definer set search_path to 'public' as $function$
declare v_id uuid; v_fid uuid; v_lat double precision; v_lng double precision; e record; th_title text; th_body text;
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
  if exists (select 1 from message_template_texts x join languages l on l.code = x.language_code and l.active where x.key = 'sos.alert' and x.language_code = 'th') then
    select r.title, r.body into th_title, th_body from app.render_message('sos.alert', 'th', '{}'::jsonb) r;
  end if;
  insert into notifications (user_id, kind, title, body, title_th, body_th, data)
    select p.id, 'alerts', e.title, e.body, th_title, th_body, jsonb_build_object('sosId', v_id, 'messageKey', 'sos.alert', 'messageParams', '{}'::jsonb)
    from profiles p where p.role = 'master' or (p.role = 'franchise' and p.franchise_id is not distinct from v_fid and v_fid is not null);
  return v_id;
end $function$;
