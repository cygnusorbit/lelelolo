import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const TOKEN = 'ExponentPushToken[lang1]';
const THAI = /[฀-๿]/;
const CAT_PLUMB = '00000000-0000-4000-8000-000000000101';
let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const withTokens = (...users: string[]) => su(users.map((u, i) => `insert into device_push_tokens (user_id, token, platform, app) values ('${u}', 'ExponentPushToken[t${i}${u.slice(-2)}]', 'ios', 'customer')`).join(';'));

beforeEach(async () => {
  db = await makeDb();
  await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
});

describe('device language', () => {
  it('a phone saves its language, anything unknown becomes English, and the language follows the latest registration', async () => {
    await as(db, ID.custA, `select public.register_push_token('${TOKEN}', 'ios', 'customer')`);
    expect((await db.query<{ locale: string }>('select locale from device_push_tokens')).rows).toEqual([{ locale: 'en' }]);
    await as(db, ID.custA, `select public.register_push_token('${TOKEN}', 'ios', 'customer', 'th')`);
    expect((await db.query<{ locale: string }>('select locale from device_push_tokens')).rows).toEqual([{ locale: 'th' }]);
    await as(db, ID.custA, `select public.register_push_token('${TOKEN}', 'ios', 'customer', 'xx')`);
    expect((await db.query<{ locale: string }>('select locale from device_push_tokens')).rows).toEqual([{ locale: 'en' }]);
  });
  it('anonymous callers still cannot register', async () => {
    expect(await errorOf(db, 'anon', `select public.register_push_token('${TOKEN}', 'ios', 'customer', 'th')`)).not.toBeNull();
  });
});

describe('queued notifications carry Thai text', () => {
  it('every kind of notification has Thai text, and the Thai text leaks nothing', async () => {
    await withTokens(ID.custA, ID.vendorA);
    await as(db, ID.custA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','my secret address is 12 Soi 5')`);
    await su(`update orders set proof_photo_count = 1 where id = '${ID.orderA}'`);
    for (const st of ['accepted', 'on_the_way', 'arrived', 'started', 'done']) await su(`update orders set status = '${st}' where id = '${ID.orderA}'`);
    const [placed] = await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${ID.offerA}","quantity":1}]'::jsonb, null, 'cash') as id`);
    await su(`update orders set status = 'cancelled' where id = '${placed?.id}'`);
    const [req] = await as<{ id: string }>(db, ID.custA, `select public.create_request('${CAT_PLUMB}', 'Leaking tap', 50000, 'cash', 13.7563, 100.5018) as id`);
    await as(db, ID.vendorA, `select public.respond_to_request('${req?.id}', 44500, 15)`);
    const { rows } = await db.query<{ title: string; title_th: string | null; body: string; body_th: string | null }>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, body, (select r.body from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as body_th from push_outbox`);
    expect(rows.length).toBeGreaterThanOrEqual(9);
    for (const r of rows) {
      expect(r.title_th, r.title).toMatch(THAI);
      if (r.body !== '') expect(r.body_th, r.title).toMatch(THAI);
      if (r.body === '') expect(r.body_th).toBe('');
    }
    const all = JSON.stringify(rows);
    expect(all).not.toContain('secret');
    expect(all).not.toContain('44500');
  });
});
