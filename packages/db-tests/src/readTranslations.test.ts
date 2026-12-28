import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, true, 30)`);
});

type T = { entity_id: string; field: string; text_value: string };
const promoWithVi = async (): Promise<string> => {
  const id = (await as<{ id: string }>(db, ID.master, `select public.save_promo(null, null, 'Hello', 'Body', 'look_around', null, null, null, 0, true) as id`))[0]!.id;
  await as(db, ID.master, `select public.save_translation('promo', '${id}', 'title', 'vi', 'Xin chào', 'typed')`);
  return id;
};
const noticeToA = async (): Promise<string> => {
  await as(db, ID.staffA, `select public.send_notice('${ID.fA}', 'Hello', 'Body', 'สวัสดี', 'ข้อความ')`);
  const id = (await as<{ id: string }>(db, ID.master, `select id from notices order by created_at desc limit 1`))[0]!.id;
  await as(db, ID.master, `select public.save_translation('notice', '${id}', 'title', 'vi', 'Xin chào', 'typed')`);
  return id;
};

describe('reading translations', () => {
  it('anyone can read the translation of a live promo in a switched-on language', async () => {
    const id = await promoWithVi();
    const rows = await as<T>(db, 'anon', `select * from public.my_promo_translations(array['${id}']::uuid[], 'vi')`);
    expect(rows).toEqual([{ entity_id: id, field: 'title', text_value: 'Xin chào' }]);
  });
  it('English, another language and an empty list give nothing', async () => {
    const id = await promoWithVi();
    expect(await as<T>(db, 'anon', `select * from public.my_promo_translations(array['${id}']::uuid[], 'en')`)).toEqual([]);
    expect(await as<T>(db, 'anon', `select * from public.my_promo_translations(array['${id}']::uuid[], 'ja')`)).toEqual([]);
    expect(await as<T>(db, 'anon', `select * from public.my_promo_translations(array[]::uuid[], 'vi')`)).toEqual([]);
  });
  it('a promo that is switched off is not readable, and neither is a switched-off language', async () => {
    const id = await promoWithVi();
    await as(db, ID.master, `select public.save_promo('${id}', null, 'Hello', 'Body', 'look_around', null, null, null, 0, false)`);
    expect(await as<T>(db, 'anon', `select * from public.my_promo_translations(array['${id}']::uuid[], 'vi')`)).toEqual([]);
    await as(db, ID.master, `select public.save_promo('${id}', null, 'Hello', 'Body', 'look_around', null, null, null, 0, true)`);
    await as(db, ID.master, `select public.set_language('vi', 'Vietnamese', 'Tiếng Việt', false, false, 30)`);
    expect(await as<T>(db, 'anon', `select * from public.my_promo_translations(array['${id}']::uuid[], 'vi')`)).toEqual([]);
  });
  it('a Customer reads the translation of a notice they received, and nobody else does', async () => {
    const id = await noticeToA();
    expect(await as<T>(db, ID.custA, `select * from public.my_notice_translations('vi')`)).toEqual([{ entity_id: id, field: 'title', text_value: 'Xin chào' }]);
    expect(await as<T>(db, ID.custB, `select * from public.my_notice_translations('vi')`)).toEqual([]);
    expect(await as<T>(db, ID.custA, `select * from public.my_notice_translations('en')`)).toEqual([]);
    expect(await errorOf(db, 'anon', `select * from public.my_notice_translations('vi')`)).not.toBeNull();
  });
  it('a phone can register a switched-on language; anything else is saved as English', async () => {
    await as(db, ID.custA, `select public.register_push_token('ExponentPushToken[v1]', 'ios', 'customer', 'vi')`);
    await as(db, ID.custA, `select public.register_push_token('ExponentPushToken[v2]', 'ios', 'customer', 'xx')`);
    const rows = await as<{ token: string; locale: string }>(db, ID.custA, `select token, locale from device_push_tokens where user_id = '${ID.custA}' order by token`);
    expect(rows).toEqual([{ token: 'ExponentPushToken[v1]', locale: 'vi' }, { token: 'ExponentPushToken[v2]', locale: 'en' }]);
  });
});

describe('my languages', () => {
  type L = { code: string };
  const codes = async (who: string) => (await as<L>(db, who, 'select code from public.my_languages()')).map((r) => r.code);
  it('someone with no Country, or not signed in, gets every language that is switched on', async () => {
    expect(await codes('anon')).toEqual(['en', 'th', 'vi']);
    expect(await codes(ID.custA)).toEqual(['en', 'th', 'vi']);
  });
  it('a Country limits the list to the languages it offers, in the Master order', async () => {
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false); update franchises set country_id = (select id from countries where code = 'TH') where id = '${ID.fA}'`);
    expect(await codes(ID.custA)).toEqual(['en', 'th']);
    const th = (await as<{ id: string }>(db, 'anon', `select id from countries where code = 'TH'`))[0]!.id;
    await as(db, ID.master, `select public.set_country_languages('${th}', array['th', 'en', 'vi'])`);
    expect(await codes(ID.custA)).toEqual(['en', 'th', 'vi']);
    expect(await codes(ID.custB)).toEqual(['en', 'th', 'vi']);
  });
});
