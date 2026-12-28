-- Step 5e-5: the platform's invitation messages and the /invite/<token> page use message templates, so every switched-on language can have them.
-- English and Thai are copied word for word from the old code (campaign_body in 0093 and the invite page).
-- A language that is off, or has no text yet, gets English (render_message). A campaign's own message and the franchise's message still win.

insert into message_templates (key, title_en, body_en) values
  ('invite.invite', 'Invitation', 'Hi {name}, you are invited to put your services on lelelolo, where customers nearby find and book you. Join free: {link}'),
  ('invite.reminder', 'Invitation reminder', 'Hi {name}, a reminder: customers nearby are looking for providers like you on lelelolo. Join free: {link}'),
  ('invite.nudge', 'Finish your shop', 'Hi {name}, your lelelolo shop is almost ready. Open the app to add your photo, services and hours so customers can find you: {link}'),
  ('invite.live', 'Your shop is live', 'Hi {name}, your lelelolo shop is live. Customers nearby can now find and book you.'),
  ('invite.tip', 'Tip', 'Tip: switch the app to Online during your working hours and answer requests quickly. That is how most providers win their first job.'),
  ('invite.stop', 'Stop these messages', 'Stop these messages: {link}'),
  ('invite.name_fallback', 'Name when unknown', 'there'),
  ('invite.page_title', '{sender} invites you to put your services online', 'Customers near you find your shop on a map, chat, book and pay in the app. Open the partner app to get started.'),
  ('invite.open_app', 'Open the partner app', 'No app yet? Install the lelelolo partner app from your app store, then open this link again.'),
  ('invite.stopped', 'We will not message you again.', ''),
  ('invite.stop_button', 'Stop these messages', '')
on conflict (key) do nothing;

insert into message_template_texts (key, language_code, title, body, source) values
  ('invite.invite', 'th', 'คำเชิญ', 'สวัสดี {name} เชิญคุณลงบริการบน lelelolo ให้ลูกค้าใกล้ๆ ค้นหาและจองคุณ สมัครฟรี: {link}', 'typed'),
  ('invite.reminder', 'th', 'เตือนความจำคำเชิญ', 'สวัสดี {name} เตือนความจำ: ลูกค้าใกล้ๆ กำลังมองหาผู้ให้บริการอย่างคุณบน lelelolo สมัครฟรี: {link}', 'typed'),
  ('invite.nudge', 'th', 'ทำร้านของคุณให้เสร็จ', 'สวัสดี {name} ร้านของคุณบน lelelolo เกือบพร้อมแล้ว เปิดแอปเพื่อเพิ่มรูป บริการ และเวลาทำการ ลูกค้าจะได้พบคุณ: {link}', 'typed'),
  ('invite.live', 'th', 'ร้านของคุณเปิดแล้ว', 'สวัสดี {name} ร้านของคุณบน lelelolo เปิดแล้ว ลูกค้าใกล้ๆ ค้นหาและจองคุณได้แล้ว', 'typed'),
  ('invite.tip', 'th', 'เคล็ดลับ', 'เคล็ดลับ: เปิดสถานะออนไลน์ในเวลาทำงานและตอบคำขอให้เร็ว ผู้ให้บริการส่วนใหญ่ได้งานแรกด้วยวิธีนี้', 'typed'),
  ('invite.stop', 'th', 'หยุดรับข้อความ', 'หยุดรับข้อความ: {link}', 'typed'),
  ('invite.name_fallback', 'th', 'ชื่อเมื่อไม่ทราบ', 'คุณ', 'typed'),
  ('invite.page_title', 'th', '{sender} เชิญคุณเปิดร้านบนแอป', 'ลูกค้าใกล้คุณจะเห็นร้านบนแผนที่ คุยแชท จอง และชำระเงินได้ในแอป เปิดแอปพาร์ทเนอร์เพื่อเริ่มต้น', 'typed'),
  ('invite.open_app', 'th', 'เปิดแอปพาร์ทเนอร์', 'ยังไม่มีแอป? ติดตั้งแอปพาร์ทเนอร์ของ lelelolo จากร้านแอปของคุณ แล้วเปิดลิงก์นี้อีกครั้ง', 'typed'),
  ('invite.stopped', 'th', 'เราจะไม่ส่งข้อความถึงคุณอีก', '', 'typed'),
  ('invite.stop_button', 'th', 'ไม่รับข้อความอีก', '', 'typed')
on conflict (key, language_code) do nothing;

-- The message a recipient gets, in the campaign's language. Order for the first message: the campaign's own text, the franchise's text in that language,
-- the franchise's English text (not for Thai), then the platform's template. Every other step uses the platform's template.
create or replace function app.campaign_body(p_recipient uuid, p_step text) returns text language plpgsql stable security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; f franchises; s campaign_settings; nm text; link text; tpl text; body text; prm jsonb; v_key text;
begin
  select * into r from invite_recipients where id = p_recipient;
  select * into c from invite_campaigns where id = r.campaign_id;
  select * into f from franchises where id = c.franchise_id;
  select * into s from campaign_settings;
  select x.body into nm from app.render_message('invite.name_fallback', c.language, '{}'::jsonb) x;
  nm := coalesce(nullif(r.name, ''), nm);
  link := s.link_base || '/invite/' || r.token;
  prm := jsonb_build_object('name', nm, 'link', link);
  if p_step = 'invite' then
    tpl := coalesce(c.template,
      (select t.text_value from translations t where t.entity = 'franchise' and t.entity_id = f.id and t.field = 'body' and t.language_code = c.language),
      case when c.language = 'th' then null else f.invite_template_en end);
    if tpl is not null then
      body := replace(replace(tpl, '{name}', nm), '{link}', link);
      if position(link in body) = 0 then body := body || ' ' || link; end if;
    else
      select x.body into body from app.render_message('invite.invite', c.language, prm) x;
    end if;
  else
    v_key := case p_step when 'reminder' then 'invite.reminder' when 'nudge' then 'invite.nudge' when 'live' then 'invite.live' else 'invite.tip' end;
    select x.body into body from app.render_message(v_key, c.language, prm) x;
  end if;
  return body || E'\n' || (select x.body from app.render_message('invite.stop', c.language, prm) x);
end $$;

-- What the invitation page shows, in the campaign's language (the page has no sign-in, so the texts come with the invitation).
create or replace function public.open_invite(p_token text) returns jsonb language plpgsql security definer set search_path = public as $$
declare r invite_recipients; c invite_campaigns; f franchises; v_brand text; v_prm jsonb; v_texts jsonb;
begin
  if p_token is null or p_token !~ '^[0-9a-f]{16}$' then return jsonb_build_object('valid', false); end if;
  select * into r from invite_recipients where token = p_token;
  if r.id is null then return jsonb_build_object('valid', false); end if;
  select * into c from invite_campaigns where id = r.campaign_id;
  select * into f from franchises where id = c.franchise_id;
  update invite_recipients set open_count = open_count + 1, opened_at = coalesce(opened_at, now()) where id = r.id;
  v_brand := case when f.plan = 'white_label' and app.franchise_unpaid_stage(f.id) < 3 then f.display_name end;
  v_prm := jsonb_build_object('sender', coalesce(v_brand, 'lelelolo'));
  v_texts := jsonb_build_object(
    'page_title', (select x.title from app.render_message('invite.page_title', c.language, v_prm) x),
    'page_body', (select x.body from app.render_message('invite.page_title', c.language, v_prm) x),
    'open_app', (select x.title from app.render_message('invite.open_app', c.language, v_prm) x),
    'open_app_note', (select x.body from app.render_message('invite.open_app', c.language, v_prm) x),
    'stopped', (select x.title from app.render_message('invite.stopped', c.language, v_prm) x),
    'stop_button', (select x.title from app.render_message('invite.stop_button', c.language, v_prm) x));
  return jsonb_build_object('valid', true, 'language', c.language, 'brand', v_brand, 'opted_out', r.opted_out_at is not null, 'texts', v_texts);
end $$;
