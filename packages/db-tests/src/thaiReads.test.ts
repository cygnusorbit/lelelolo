import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

// Step 5d-1: the apps read Thai from the translations like any other language, so the read functions must return it.
describe('Thai is read from translations', () => {
  it('the tier, country and badge read functions return Thai', async () => {
    expect((await as(db, 'anon', `select * from public.my_tier_texts('th') where field = 'title'`)).length).toBe(4);
    expect(await as(db, 'anon', `select text_value from public.my_country_names('th')`)).toEqual([{ text_value: 'ประเทศไทย' }]);
    await as(db, ID.master, `insert into badges (code, name_en) values ('regular', 'Regular')`);
    const badge = (await as<{ id: string }>(db, 'anon', `select id from badges where code = 'regular'`))[0]!.id;
    await as(db, ID.master, `select public.save_translation('badge', '${badge}', 'title', 'th', 'ขาประจำ', 'typed')`);
    expect(await as(db, 'anon', `select text_value from public.my_badge_names('th')`)).toEqual([{ text_value: 'ขาประจำ' }]);
    expect(await as(db, 'anon', `select * from public.my_badge_names('en')`)).toEqual([]);
  });
  it('a category disclaimer comes back in Thai too', async () => {
    await as(db, ID.master, `select public.save_translation('category', '${ID.cat}', 'body', 'th', 'คำเตือน', 'typed')`);
    expect(await as(db, 'anon', `select text_value from public.my_category_disclaimers(array['${ID.cat}']::uuid[], 'th')`)).toEqual([{ text_value: 'คำเตือน' }]);
  });
});

// Step 5d-2: English is the only required text.
describe('English is the only required text', () => {
  const promo = (title: string) => `select public.save_promo(null, null, '${title}', '', 'look_around', null, null, null, 0, true) as id`;
  it('a promo and a notice can be saved with no Thai at all', async () => {
    const id = (await as<{ id: string }>(db, ID.master, promo('Hello')))[0]!.id;
    expect((await as<{ n: number }>(db, ID.master, `select count(*)::int as n from translations where entity = 'promo' and entity_id = '${id}' and language_code = 'th'`))[0]!.n).toBe(0);
    expect((await as<{ n: number }>(db, ID.master, `select public.send_notice(null, 'Hi all', '') as n`))[0]!.n).toBeGreaterThanOrEqual(0);
  });
  it('English is still required, and a Thai title is kept as a translation when given', async () => {
    expect((await as(db, ID.master, `select 1 as x`)).length).toBe(1);
    await expect(as(db, ID.master, `select public.save_promo(null, null, ' ', '', 'look_around', null, null, null, 0, true)`)).rejects.toThrow();
    const id = (await as<{ id: string }>(db, ID.master, promo('Hello')))[0]!.id;
    await as(db, ID.master, `select public.save_translation('promo', '${id}', 'title', 'th', 'สวัสดี', 'typed')`);
    expect((await as<{ t: string }>(db, ID.master, `select text_value as t from translations where entity = 'promo' and entity_id = '${id}' and field = 'title' and language_code = 'th'`))[0]!.t).toBe('สวัสดี');
  });
  it('a notice keeps no Thai copy in the inbox or the push queue (its Thai is a translation)', async () => {
    await as(db, ID.master, `select public.send_notice(null, 'Hi all', 'Body', 'สวัสดี', 'ข้อความ')`);
    const cols = await db.query<{ n: number }>(`select count(*)::int as n from information_schema.columns where table_name in ('notifications', 'push_outbox') and column_name in ('title_th', 'body_th')`);
    expect(cols.rows[0]!.n).toBe(0);
    expect(await as(db, ID.custA, `select title, body from notifications where title = 'Hi all'`)).toEqual([{ title: 'Hi all', body: 'Body' }]);
  });
});
