import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

type Card = { offer_id: string; vendor_id: string; discount_percent: number; discount_price_minor: number; price_minor: number; distance_m: number | null };
const cards = async (who: string, args = '') => (await as<{ r: Card[] }>(db, who, `select public.offer_cards(${args}) as r`))[0]!.r;
const today = `(now() at time zone 'Asia/Bangkok')::date`;
// offerA (Vendor A, 30000) goes on sale at 20000; offerA2 belongs to an offline Vendor
const sale = (extra = '') => su(`update offers set discount_price_minor = 20000 ${extra} where id = '${ID.offerA}'`);

describe('offer cards', () => {
  it('shows nothing until an offer has a live discount, then the real percent', async () => {
    expect(await cards(ID.custA)).toEqual([]);
    await sale();
    const [c] = await cards(ID.custA);
    expect(c).toMatchObject({ offer_id: ID.offerA, vendor_id: ID.vendorA, price_minor: 30000, discount_price_minor: 20000, discount_percent: 33 });
  });
  it('leaves out an expired discount, an offline Vendor, an inactive offer and a sold-out offer', async () => {
    await sale(`, discount_ends_on = ${today} - 1`);
    expect(await cards(ID.custA)).toEqual([]);
    await sale(`, discount_ends_on = ${today}`);
    expect(await cards(ID.custA)).toHaveLength(1);
    await su(`update offers set discount_price_minor = 25000 where id = '${ID.offerA2}'`);
    expect(await cards(ID.custA)).toHaveLength(1); // Vendor A2 is offline
    await su(`update offers set active = false where id = '${ID.offerA}'`);
    expect(await cards(ID.custA)).toEqual([]);
    await su(`update offers set active = true, stock = 0 where id = '${ID.offerA}'`);
    expect(await cards(ID.custA)).toEqual([]);
  });
  it('is open to a visitor who is not signed in', async () => {
    await sale();
    expect(await cards('anon')).toHaveLength(1);
  });
  it('sorts by distance when a place is given and never stores the place', async () => {
    await sale();
    await su(`update vendors set online = true where id = '${ID.vendorA2}'; update offers set discount_price_minor = 25000 where id = '${ID.offerA2}'`);
    const near = await cards(ID.custA, '13.7601, 100.5');
    expect(near.map((c) => c.offer_id)).toEqual([ID.offerA2, ID.offerA]);
    expect(near[0]!.distance_m).toBeLessThan(near[1]!.distance_m!);
    const far = await cards(ID.custA, '13.7501, 100.5');
    expect(far.map((c) => c.offer_id)).toEqual([ID.offerA, ID.offerA2]);
    expect((await cards(ID.custA))[0]!.distance_m).toBeNull();
  });
  it('the Master can switch the row off or cap it, per Country', async () => {
    await sale();
    await su(`update vendors set online = true where id = '${ID.vendorA2}'; update offers set discount_price_minor = 25000 where id = '${ID.offerA2}'`);
    expect(await cards(ID.custA)).toHaveLength(2);
    expect(await errorOf(db, ID.master, `update countries set offer_cards_limit = 1 where code = 'TH'`)).toBeNull();
    expect(await cards(ID.custA, 'null, null, 5')).toHaveLength(1);
    expect(await errorOf(db, ID.master, `update countries set offer_cards_limit = 0 where code = 'TH'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update countries set offer_cards_limit = 31 where code = 'TH'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update countries set offer_cards_enabled = false where code = 'TH'`)).toBeNull();
    expect(await cards(ID.custA)).toEqual([]);
    await as(db, ID.custA, `update countries set offer_cards_enabled = true where code = 'TH'`); // a Customer changes nothing (no row is allowed)
    expect(await cards(ID.custA)).toEqual([]);
  });
  it('shows only the Country of the person: a Vendor in another Country is not listed', async () => {
    await su(`insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`);
    await su(`update franchises set country_id = (select id from countries where code = 'VN') where id = '${ID.fB}'`);
    await sale();
    await su(`update vendors set approved = true, online = true where id = '${ID.vendorB}'; insert into offers (franchise_id, vendor_id, category_id, title, price_minor, discount_price_minor) values ('${ID.fB}', '${ID.vendorB}', '${ID.cat}', 'Fix sink', 100000, 50000)`);
    expect((await cards(ID.custA)).map((c) => c.vendor_id)).toEqual([ID.vendorA]);
    const vn = await cards(ID.custB);
    expect(vn).toHaveLength(1);
    expect(vn[0]).toMatchObject({ vendor_id: ID.vendorB, discount_percent: 50 });
  });
  it('gives one percent per Vendor for the Offer tag: the biggest live one', async () => {
    const pct = async (who: string) => (await as<{ r: { vendor_id: string; percent: number }[] }>(db, who, `select public.vendor_offer_percents() as r`))[0]!.r;
    expect(await pct(ID.custA)).toEqual([]);
    await sale();
    await su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor, discount_price_minor) values ('${ID.fA}', '${ID.vendorA}', '${ID.cat}', 'Big sale', 10000, 2000)`);
    expect(await pct(ID.custA)).toEqual([{ vendor_id: ID.vendorA, percent: 80 }]);
    expect(await pct('anon')).toEqual([{ vendor_id: ID.vendorA, percent: 80 }]);
  });
  it('the Home widget list has offer_cards right after promos', async () => {
    const rows = await as<{ widget_key: string }>(db, ID.custA, `select widget_key from public.get_home_widgets('customer')`);
    const keys = rows.map((r) => r.widget_key);
    expect(keys.indexOf('offer_cards')).toBe(keys.indexOf('promos') + 1);
  });
  it('gives one percent per service for the Service badge: the biggest live one, in the Country of the person', async () => {
    const pct = async (who: string) => (await as<{ r: { category_id: string; percent: number }[] }>(db, who, `select public.category_offer_percents() as r`))[0]!.r;
    expect(await pct(ID.custA)).toEqual([]);
    await sale();
    await su(`insert into offers (franchise_id, vendor_id, category_id, title, price_minor, discount_price_minor) values ('${ID.fA}', '${ID.vendorA}', '${ID.cat}', 'Big sale', 10000, 5000)`);
    expect(await pct(ID.custA)).toEqual([{ category_id: ID.cat, percent: 50 }]);
    expect(await pct('anon')).toEqual([{ category_id: ID.cat, percent: 50 }]);
    await su(`update offers set discount_ends_on = ${today} - 1 where title = 'Big sale'`);
    expect(await pct(ID.custA)).toEqual([{ category_id: ID.cat, percent: 33 }]);
  });
});
