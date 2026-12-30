import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const VN = `insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`;
beforeEach(async () => { db = await makeDb(); });

describe('country settings', () => {
  it('Thailand starts with its basics and a new country must be given its own', async () => {
    const th = (await as<Record<string, string>>(db, 'anon', `select currency, default_language, time_zone, phone_code, date_format, distance_unit from countries where code = 'TH'`))[0]!;
    expect(th).toEqual({ currency: 'THB', default_language: 'th', time_zone: 'Asia/Bangkok', phone_code: '+66', date_format: 'dmy', distance_unit: 'km' });
    expect(await errorOf(db, ID.master, `insert into countries (code, name_en) values ('LA', 'Laos')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, VN)).toBeNull();
  });
  it('refuses a time zone that does not exist, a bad phone code and a bad format', async () => {
    const bad = (col: string, val: string) => VN.replace("'VN'", "'XX'").replace(col, val);
    expect(await errorOf(db, ID.master, bad("'Asia/Ho_Chi_Minh'", "'Mars/Olympus'"))).toContain('unknown time zone');
    expect(await errorOf(db, ID.master, bad("'+84'", "'84'"))).not.toBeNull();
    expect(await errorOf(db, ID.master, bad("'dmy'", "'xyz'"))).not.toBeNull();
    expect(await errorOf(db, ID.master, bad("'km'", "'furlong'"))).not.toBeNull();
  });
  it('the currency is only the default for new shops, so it can change; existing shops keep theirs', async () => {
    expect(await errorOf(db, ID.master, `update countries set currency = 'USD' where code = 'TH'`)).toBeNull();
    expect((await db.query<{ currency: string }>(`select currency from vendors where id = '${ID.vendorA}'`)).rows[0]!.currency).toBe('THB');
    await su(VN);
    expect(await errorOf(db, ID.master, `update countries set currency = 'USD' where code = 'VN'`)).toBeNull();
    expect(await errorOf(db, ID.master, `update countries set time_zone = 'Asia/Tokyo' where code = 'VN'`)).toBeNull();
    expect(await errorOf(db, ID.master, `update countries set time_zone = 'Nowhere/Land' where code = 'VN'`)).toContain('unknown time zone');
  });
  it('offers and orders take the currency of their shop, whatever the app sends', async () => {
    await su(`${VN}; update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
    await su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor, currency) values ('${ID.fB}', '${ID.vendorB}', '${ID.cat}', 'Fix a tap', 500, 'THB')`);
    await su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fA}', '${ID.vendorA}', '${ID.cat}', 'Paint a wall', 900)`);
    const cur = async (title: string) => (await db.query<{ currency: string }>(`select currency from offers where title = '${title}'`)).rows[0]!.currency;
    expect(await cur('Fix a tap')).toBe('VND');
    expect(await cur('Paint a wall')).toBe('THB');
    expect((await db.query<{ currency: string }>(`select currency from orders where id = '${ID.orderA}'`)).rows[0]!.currency).toBe('THB');
  });
  it('the apps read the basics of their own country, and a visitor gets the first country', async () => {
    const mine = (await as<{ s: Record<string, string> }>(db, ID.custA, 'select public.my_country_settings() as s'))[0]!.s;
    expect(mine).toEqual({ code: 'TH', currency: 'THB', language: 'th', time_zone: 'Asia/Bangkok', phone_code: '+66', date_format: 'dmy', distance_unit: 'km' });
    const visitor = (await as<{ s: Record<string, string> }>(db, 'anon', 'select public.my_country_settings() as s'))[0]!.s;
    expect(visitor.code).toBe('TH');
    await su(`${VN}; update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
    const vn = (await as<{ s: Record<string, string> }>(db, ID.custB, 'select public.my_country_settings() as s'))[0]!.s;
    expect(vn.code).toBe('VN');
    expect(vn.currency).toBe('VND');
    expect(vn.phone_code).toBe('+84');
  });
});
