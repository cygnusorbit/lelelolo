import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const invite = async (lang: string) => {
  const c = (await as<{ id: string }>(db, ID.staffA, `select public.create_campaign('${ID.fA}', 'c ${lang}', 'sms', '${lang}', null, null) as id`))[0]!.id;
  await as(db, ID.staffA, `select public.add_campaign_recipients('${c}', '[{"contact":"0812345678","name":"Mali"}]'::jsonb, 'they asked us to')`);
  const r = await db.query<{ id: string; token: string }>(`select id, token from invite_recipients where campaign_id = '${c}'`);
  return r.rows[0]!;
};
const body = async (id: string, step: string) => (await db.query<{ b: string }>(`select app.campaign_body('${id}', '${step}') as b`)).rows[0]!.b;
const page = async (token: string) => (await as<{ r: { language: string; texts: Record<string, string> } }>(db, 'anon', `select public.open_invite('${token}') as r`))[0]!.r;

describe('invitation messages and page in each language', () => {
  it('English and Thai read as they did before', async () => {
    const en = await invite('en');
    expect(await body(en.id, 'invite')).toBe(`Hi Mali, you are invited to put your services on lelelolo, where customers nearby find and book you. Join free: https://lelelolo.com/invite/${en.token}\nStop these messages: https://lelelolo.com/invite/${en.token}`.replace('https://lelelolo.com', (await db.query<{ l: string }>('select link_base as l from campaign_settings')).rows[0]!.l));
    const th = await invite('th');
    expect(await body(th.id, 'live')).toMatch(/^สวัสดี Mali ร้านของคุณบน lelelolo เปิดแล้ว.*\nหยุดรับข้อความ: /s);
    expect((await page(th.token)).texts.stop_button).toBe('ไม่รับข้อความอีก');
    expect((await page(en.token)).texts.page_title).toBe('lelelolo invites you to put your services online');
  });
  it('a new language gets its own text once the Master writes it; until then it reads English', async () => {
    const vi = await invite('vi');
    expect(await body(vi.id, 'tip')).toMatch(/^Tip: switch the app to Online/);
    expect((await page(vi.token)).texts.open_app).toBe('Open the partner app');
    await as(db, ID.master, `select public.save_message_text('invite.tip', 'vi', 'Mẹo', 'Mẹo: bật Online trong giờ làm việc.', 'typed')`);
    await as(db, ID.master, `select public.save_message_text('invite.stop', 'vi', 'Dừng', 'Dừng nhận tin: {link}', 'typed')`);
    await as(db, ID.master, `select public.save_message_text('invite.open_app', 'vi', 'Mở ứng dụng đối tác', 'Chưa có ứng dụng?', 'typed')`);
    expect(await body(vi.id, 'tip')).toMatch(/^Mẹo: bật Online trong giờ làm việc\.\nDừng nhận tin: .+\/invite\/[0-9a-f]{16}$/);
    const p = await page(vi.token);
    expect(p.language).toBe('vi');
    expect(p.texts).toMatchObject({ open_app: 'Mở ứng dụng đối tác', open_app_note: 'Chưa có ứng dụng?' });
  });
  it('the campaign\'s own message and the franchise\'s English message still win over the platform text', async () => {
    await su(`update franchises set invite_template_en = 'Our own invite for {name}: {link}' where id = '${ID.fA}'`);
    const en = await invite('en');
    expect(await body(en.id, 'invite')).toMatch(/^Our own invite for Mali: .+\nStop these messages: /);
  });
  it('the white-label brand is the sender in the page title', async () => {
    await su(`update franchises set plan = 'white_label', display_name = 'Home Pros' where id = '${ID.fA}'`);
    const en = await invite('en');
    expect((await page(en.token)).texts.page_title).toBe('Home Pros invites you to put your services online');
  });
});
