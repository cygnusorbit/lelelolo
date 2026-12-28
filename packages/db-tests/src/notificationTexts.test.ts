import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return db.query<Record<string, string>>(sql); };
const texts = (who: string, lang: string) => as<{ id: string; title: string; body: string }>(db, who, `select * from public.my_notification_texts('${lang}')`);

describe('my_notification_texts', () => {
  beforeEach(async () => {
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
    await as(db, ID.master, `select public.save_message_text('rebook.reminder', 'vi', 'Đặt lại {shop}', 'Hãy đặt lại {shop}', 'typed')`);
    await su(`select app.queue_message('${ID.custA}', 'rebook.reminder', '{"shop":"Som"}'::jsonb, '{"kind":"promotions"}'::jsonb)`);
    await su(`insert into notifications (user_id, kind, title, body) values ('${ID.custA}', 'orders', 'Plain notice', 'No template')`);
  });
  it('gives the text in the asked language with the values filled in, and leaves out notifications without a template', async () => {
    const vi = await texts(ID.custA, 'vi');
    expect(vi).toHaveLength(1);
    expect(vi[0]).toMatchObject({ title: 'Đặt lại Som', body: 'Hãy đặt lại Som' });
    expect((await texts(ID.custA, 'th'))[0]!.title).not.toContain('{');
  });
  it('falls back to English for a language with no text, an unknown language or an empty one', async () => {
    const storedEn = (await su(`select title from notifications where user_id = '${ID.custA}' and data->>'messageKey' = 'rebook.reminder'`)).rows[0]!['title'];
    for (const l of ['en', 'xx', '']) expect((await texts(ID.custA, l))[0]!.title, l).toBe(storedEn);
  });
  it('a switched-off language gives English, and nobody sees another person\'s notifications', async () => {
    const storedEn = (await su(`select title from notifications where user_id = '${ID.custA}' and data->>'messageKey' = 'rebook.reminder'`)).rows[0]!['title'];
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect((await texts(ID.custA, 'vi'))[0]!.title).toBe(storedEn);
    const mine = new Set((await texts(ID.custA, 'en')).map((r) => r.id));
    expect((await texts(ID.vendorA, 'en')).filter((r) => mine.has(r.id))).toEqual([]);
    expect(await errorOf(db, 'anon', `select * from public.my_notification_texts('en')`)).toBeTruthy();
  });
});
