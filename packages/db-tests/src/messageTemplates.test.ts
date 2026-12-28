import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
  await as(db, ID.master, `select public.save_message_template('order.accepted', 'Order {number} accepted', '{shop} is on the way')`);
});
const text = (lang: string, title: string, body = '', source = 'typed', key = 'order.accepted') =>
  `select public.save_message_text('${key}', '${lang}', '${title}', '${body}', '${source}') as wrote`;
const render = async (key: string, lang: string, params = '{}') => {
  await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`);
  return (await db.query<{ title: string; body: string }>(`select * from app.render_message('${key}', '${lang}', '${params}'::jsonb)`)).rows;
};

describe('message templates', () => {
  it('only the Master writes; the key, the English title and the lengths are checked', async () => {
    expect(await errorOf(db, ID.staffA, `select public.save_message_template('a.b', 'x', '')`)).toContain('only the master');
    expect(await errorOf(db, ID.custA, `select public.save_message_template('a.b', 'x', '')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `select public.save_message_template('Bad Key', 'x', '')`)).toContain('not a message key');
    expect(await errorOf(db, ID.master, `select public.save_message_template('a.b', '  ', '')`)).toContain('title in English');
    expect(await errorOf(db, ID.master, `select public.save_message_template('a.b', '${'x'.repeat(121)}', '')`)).toContain('title in English');
    expect(await errorOf(db, ID.master, `select public.save_message_template('a.b', 'x', '${'x'.repeat(301)}')`)).toContain('longer than 300');
    expect(await errorOf(db, ID.staffA, text('vi', 'x'))).toContain('only the master');
    expect(await errorOf(db, ID.master, text('en', 'x'))).toContain('English is the base');
    expect(await errorOf(db, ID.master, text('xx', 'x'))).toContain('unknown or switched-off');
    expect(await errorOf(db, ID.master, text('vi', 'x', '', 'typed', 'no.such'))).toContain('message not found');
    expect(await errorOf(db, ID.master, text('vi', ' '))).toContain('1 to 120');
    expect(await errorOf(db, ID.master, text('vi', 'x', 'x'.repeat(301)))).toContain('longer than 300');
  });
  it('the tables cannot be written directly, and only the Master reads them', async () => {
    expect(await errorOf(db, ID.master, `insert into message_templates (key, title_en) values ('a.b', 'x')`)).not.toBeNull();
    expect(await as(db, ID.custA, `select * from message_templates`)).toEqual([]);
    expect((await as(db, ID.master, `select * from message_templates where key = 'order.accepted'`)).length).toBe(1);
  });
  it('a machine text never replaces a typed one, a typed text replaces a machine one', async () => {
    expect((await as<{ wrote: boolean }>(db, ID.master, text('vi', 'máy', '', 'machine')))[0]!.wrote).toBe(true);
    expect((await as<{ wrote: boolean }>(db, ID.master, text('vi', 'gõ')))[0]!.wrote).toBe(true);
    expect((await as<{ wrote: boolean }>(db, ID.master, text('vi', 'máy hai', '', 'machine')))[0]!.wrote).toBe(false);
    expect(await as(db, ID.master, `select title, source from message_template_texts where key = 'order.accepted' and language_code = 'vi'`)).toEqual([{ title: 'gõ', source: 'typed' }]);
  });
  it('a message is read in the language asked for, filled with its values, and falls back to English', async () => {
    await as(db, ID.master, text('vi', 'Đơn {number} đã nhận', '{shop} đang đến'));
    await as(db, ID.master, text('th', 'ออเดอร์ {number} รับแล้ว', '{shop} กำลังมา'));
    const p = '{"number":"42","shop":"Som"}';
    expect(await render('order.accepted', 'vi', p)).toEqual([{ title: 'Đơn 42 đã nhận', body: 'Som đang đến' }]);
    expect(await render('order.accepted', 'th', p)).toEqual([{ title: 'ออเดอร์ 42 รับแล้ว', body: 'Som กำลังมา' }]);
    expect(await render('order.accepted', 'en', p)).toEqual([{ title: 'Order 42 accepted', body: 'Som is on the way' }]);
    expect(await render('order.accepted', 'fr', p)).toEqual([{ title: 'Order 42 accepted', body: 'Som is on the way' }]);
    expect(await render('order.accepted', 'vi')).toEqual([{ title: 'Đơn {number} đã nhận', body: '{shop} đang đến' }]);
    expect(await render('no.such', 'en')).toEqual([]);
  });
  it('a switched-off language and a removed text give English; removing a message removes its texts', async () => {
    await as(db, ID.master, text('vi', 'Xin chào'));
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect((await render('order.accepted', 'vi'))[0]!.title).toBe('Order {number} accepted');
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    expect((await render('order.accepted', 'vi'))[0]!.title).toBe('Xin chào');
    expect((await as<{ r: boolean }>(db, ID.master, `select public.delete_message_text('order.accepted', 'vi') as r`))[0]!.r).toBe(true);
    expect((await render('order.accepted', 'vi'))[0]!.title).toBe('Order {number} accepted');
    await as(db, ID.master, text('vi', 'Lại'));
    await db.exec(`reset role; delete from message_templates where key = 'order.accepted'`);
    expect(await as(db, ID.master, `select * from message_template_texts where key = 'order.accepted'`)).toEqual([]);
  });
});
