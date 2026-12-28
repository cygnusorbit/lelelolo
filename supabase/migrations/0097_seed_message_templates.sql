-- 0097: Messages as templates, step 5e-2a (nothing is switched over yet; the old send path is untouched).
-- Seeds one template for each system message the database sends today, with the English and Thai texts exactly as they are in the code now
-- (so no wording is lost). {name}-style values are filled from the values stored with each notification.
-- app.queue_message sends a template: it renders the English text (and the Thai text when there is one) for the existing inbox and push,
-- and keeps the key and the values in the notification's data (messageKey, messageParams) so the apps can show it in the person's own language (step 5e-3).
insert into message_templates (key, title_en, body_en) values
  ('order.new_request', 'New order request', 'A customer booked you. Open the app to accept.'),
  ('order.offer_chosen', 'Your offer was chosen', 'Open the app to start the job.'),
  ('order.accepted', 'Order accepted', 'Your provider accepted your order.'),
  ('order.on_the_way', 'Your provider is on the way', 'Open the app to follow the arrival.'),
  ('order.arrived', 'Your provider has arrived', ''),
  ('order.work_done', 'Work is done', 'Open the app to see the proof photos.'),
  ('order.cancelled', 'Order cancelled', ''),
  ('order.rescheduled', 'Booking time changed', ''),
  ('order.problem_reported', 'A problem was reported', 'An order you were part of has a question from the other side. Our team will look at it.'),
  ('chat.new_message', 'New message', ''),
  ('request.new_offer', 'New offer', 'A provider sent you a price. Open the app to compare.'),
  ('request.job_nearby', 'New job request nearby', 'Open the app and send your price. The request closes soon.'),
  ('dispatch.provider_late', 'Your provider may be late', 'They have not set off yet. You can message them or wait a little longer.'),
  ('dispatch.time_to_leave', 'Time to leave soon', 'Your booking starts soon. Tap On my way when you set off.'),
  ('dispatch.running_late', 'You are running late', 'Tap On my way so the customer can follow you.'),
  ('favourite.shop_open', 'A shop you follow is open', '{shop}'),
  ('favourite.new_coupon', 'A shop you follow has a new coupon', '{shop}'),
  ('favourite.new_offer', 'A shop you follow has a new offer', '{shop}'),
  ('alert.place_new_provider', 'A new provider opened near {place}', '{shop}'),
  ('rebook.reminder', '{shop} would love to see you again', 'Tap to book your next time.'),
  ('invite.joined', 'Your handyman joined', 'Someone you invited is now on lelelolo. Thank you!'),
  ('pro.on', 'Pro is on', 'Thank you. Pro tools are open to you until {date}.'),
  ('pro.granted', 'You now have Pro', 'Pro tools are open to you until {date}.'),
  ('pro.payment_failed', 'Your Pro payment did not go through', 'Please update your card in Plan and billing. Pro stays on until the end of the paid period.'),
  ('franchise.plan_on', 'Your franchise plan is on', 'Thank you. Your franchise plan is paid.'),
  ('franchise.plan_payment_failed', 'Your franchise plan payment did not go through', 'Please update your card in Plan and billing.'),
  ('payout.preparing', 'Your payout is being prepared', 'Your commission for {period} ({amount} after tax) is due. You will get a notice when it is paid.'),
  ('payout.paid', 'Your payout has been paid', 'Your payout for {period} ({amount}) was sent. Reference: {reference}'),
  ('document.approved', 'Document approved', '{label}'),
  ('document.rejected', 'Document rejected', '{label}: {reason}')
on conflict (key) do nothing;

insert into message_template_texts (key, language_code, title, body, source)
select v.key, v.language_code, v.title, v.body, 'typed'
from (values
  ('order.new_request', 'th', 'มีคำสั่งจองใหม่', 'ลูกค้าจองคุณ เปิดแอปเพื่อรับงาน'),
  ('order.offer_chosen', 'th', 'ลูกค้าเลือกข้อเสนอของคุณ', 'เปิดแอปเพื่อเริ่มงาน'),
  ('order.accepted', 'th', 'ผู้ให้บริการรับคำสั่งแล้ว', 'ผู้ให้บริการของคุณรับคำสั่งซื้อแล้ว'),
  ('order.on_the_way', 'th', 'ผู้ให้บริการกำลังเดินทางมา', 'เปิดแอปเพื่อติดตามการเดินทาง'),
  ('order.arrived', 'th', 'ผู้ให้บริการมาถึงแล้ว', ''),
  ('order.work_done', 'th', 'งานเสร็จแล้ว', 'เปิดแอปเพื่อดูรูปหลักฐาน'),
  ('order.cancelled', 'th', 'คำสั่งถูกยกเลิก', ''),
  ('order.rescheduled', 'th', 'เวลานัดหมายเปลี่ยนแปลง', ''),
  ('order.problem_reported', 'th', 'มีการแจ้งปัญหา', 'ทีมงานกำลังตรวจสอบคำสั่งซื้อที่คุณมีส่วนเกี่ยวข้อง'),
  ('chat.new_message', 'th', 'ข้อความใหม่', ''),
  ('request.new_offer', 'th', 'มีข้อเสนอใหม่', 'ผู้ให้บริการส่งราคามาให้ เปิดแอปเพื่อเปรียบเทียบ'),
  ('request.job_nearby', 'th', 'มีคำขอใช้บริการใกล้คุณ', 'เปิดแอปแล้วเสนอราคา คำขอจะปิดในไม่ช้า'),
  ('dispatch.provider_late', 'th', 'ผู้ให้บริการอาจมาช้า', 'ยังไม่ได้ออกเดินทาง คุณส่งข้อความหาหรือรอสักครู่ได้'),
  ('dispatch.time_to_leave', 'th', 'ใกล้ถึงเวลาออกเดินทาง', 'ใกล้ถึงเวลานัดแล้ว กดกำลังไปเมื่อออกเดินทาง'),
  ('dispatch.running_late', 'th', 'คุณมาช้ากว่ากำหนด', 'กดกำลังไป เพื่อให้ลูกค้าติดตามคุณได้'),
  ('favourite.shop_open', 'th', 'ร้านที่คุณติดตามเปิดแล้ว', '{shop}'),
  ('favourite.new_coupon', 'th', 'ร้านที่คุณติดตามมีคูปองใหม่', '{shop}'),
  ('favourite.new_offer', 'th', 'ร้านที่คุณติดตามมีข้อเสนอใหม่', '{shop}'),
  ('alert.place_new_provider', 'th', 'มีผู้ให้บริการใหม่ใกล้ {place}', '{shop}'),
  ('rebook.reminder', 'th', '{shop} ยินดีให้บริการคุณอีกครั้ง', 'แตะเพื่อจองครั้งถัดไป'),
  ('invite.joined', 'th', 'ช่างที่คุณเชิญเข้าร่วมแล้ว', 'ขอบคุณที่ชวนคนเก่งมาร่วมกับ lelelolo'),
  ('pro.on', 'th', 'เปิดใช้ Pro แล้ว', 'ขอบคุณ เครื่องมือ Pro เปิดให้ใช้จนถึง {date}'),
  ('pro.granted', 'th', 'คุณได้รับ Pro แล้ว', 'เครื่องมือ Pro เปิดให้ใช้จนถึง {date}'),
  ('pro.payment_failed', 'th', 'ชำระเงิน Pro ไม่สำเร็จ', 'โปรดอัปเดตบัตรใน แผนและการเรียกเก็บเงิน Pro ยังใช้ได้จนสิ้นรอบที่ชำระแล้ว'),
  ('franchise.plan_on', 'th', 'เปิดใช้แผนแฟรนไชส์แล้ว', 'ขอบคุณ ชำระค่าแผนแฟรนไชส์เรียบร้อย'),
  ('franchise.plan_payment_failed', 'th', 'ชำระค่าแผนแฟรนไชส์ไม่สำเร็จ', 'โปรดอัปเดตบัตรใน แผนและการเรียกเก็บเงิน'),
  ('payout.preparing', 'th', 'กำลังเตรียมการจ่ายค่าคอมมิชชันของคุณ', 'ค่าคอมมิชชันเดือน {period} ({amount} หลังหักภาษี) ถึงกำหนดจ่ายแล้ว คุณจะได้รับแจ้งเมื่อจ่ายเรียบร้อย'),
  ('payout.paid', 'th', 'จ่ายค่าคอมมิชชันของคุณแล้ว', 'ค่าคอมมิชชันเดือน {period} ({amount}) โอนแล้ว เลขอ้างอิง: {reference}'),
  ('document.approved', 'th', 'เอกสารได้รับการอนุมัติ', '{label}'),
  ('document.rejected', 'th', 'เอกสารไม่ผ่าน', '{label}: {reason}')
) as v(key, language_code, title, body)
where exists (select 1 from languages where code = 'th')
on conflict (key, language_code) do nothing;

create function app.queue_message(p_user uuid, p_key text, p_params jsonb default '{}'::jsonb, p_data jsonb default '{}'::jsonb) returns void
language plpgsql security definer set search_path = public as $$
declare e record; th_title text; th_body text;
begin
  select r.title, r.body into e from app.render_message(p_key, 'en', p_params) r;
  if not found then raise exception 'unknown message %', p_key; end if;
  if exists (select 1 from message_template_texts x join languages l on l.code = x.language_code and l.active where x.key = p_key and x.language_code = 'th') then
    select r.title, r.body into th_title, th_body from app.render_message(p_key, 'th', p_params) r;
  end if;
  perform app.queue_push(p_user, e.title, e.body, th_title, th_body,
    coalesce(p_data, '{}'::jsonb) || jsonb_build_object('messageKey', p_key, 'messageParams', coalesce(p_params, '{}'::jsonb)));
end $$;
revoke all on function app.queue_message(uuid, text, jsonb, jsonb) from public, anon, authenticated;
