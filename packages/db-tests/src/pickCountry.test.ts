import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let th = '';
let jp = '';
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const pick = async (who: string, country: string) => (await as<{ r: { changed: boolean; blocked: boolean } }>(db, who, `select public.set_my_country('${country}') as r`))[0]!.r;
const currency = async (who: string, sent: string | null = null) => (await as<{ s: { currency: string } }>(db, who, `select public.my_country_settings(${sent ? `'${sent}'` : 'null'}) as s`))[0]!.s.currency;
const square = (lat: number, lng: number) => JSON.stringify([[lat - 0.2, lng - 0.2], [lat - 0.2, lng + 0.2], [lat + 0.2, lng + 0.2], [lat + 0.2, lng - 0.2]]);
beforeEach(async () => {
  db = await makeDb();
  await su(`insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('JP', 'Japan', 'JPY', 'en', 'Asia/Tokyo', '+81', 'ymd', 'km'), ('SG', 'Singapore', 'SGD', 'en', 'Asia/Singapore', '+65', 'dmy', 'km')`);
  const id = async (code: string) => (await db.query<{ id: string }>(`select id from countries where code = '${code}'`)).rows[0]!.id;
  th = await id('TH'); jp = await id('JP');
  await su(`update franchises set country_id = '${th}', territory = '${square(13.75, 100.5)}' where id = '${ID.fA}'; update franchises set country_id = '${jp}', territory = '${square(35.68, 139.76)}' where id = '${ID.fB}'`);
});
/** The test data has one open order per customer; a person can only move once it is finished. */
const finish = () => su(`update orders set status = 'cancelled'`);

describe('the Country button', () => {
  it('lists the Countries that have a territory, with the middle of it, also for a visitor', async () => {
    const list = async (who: string) => as<{ code: string; lat: number; lng: number; mine: boolean }>(db, who, 'select code, lat, lng, mine from public.app_countries()');
    const rows = await list(ID.custA);
    expect(rows.map((r) => [r.code, r.mine])).toEqual([['JP', false], ['TH', true]]); // Singapore has no territory
    expect(rows[0]!.lat).toBeCloseTo(35.68, 5);
    expect(rows[0]!.lng).toBeCloseTo(139.76, 5);
    expect((await list('anon')).map((r) => r.code)).toEqual(['JP', 'TH']);
  });
  it('a pick moves the customer, and the currency and promos follow', async () => {
    await finish();
    expect(await currency(ID.custA)).toBe('THB');
    const promo = (await as<{ id: string }>(db, ID.master, `select public.save_promo(null, null, 'Tokyo', '', 'rewards', null, null, null, 0, true) as id`))[0]!.id;
    await as(db, ID.master, `select public.set_promo_country('${promo}', '${jp}')`);
    const promos = async (who: string, sent: string | null = null) => (await as<{ id: string }>(db, who, `select id from public.my_home_promos(${sent ? `'${sent}'` : 'null'})`)).map((r) => r.id);
    expect(await promos(ID.custA)).not.toContain(promo);
    expect(await pick(ID.custA, jp)).toEqual({ changed: true, blocked: false });
    expect(await currency(ID.custA)).toBe('JPY');
    expect(await promos(ID.custA)).toContain(promo);
    // a visitor: only the Country their app sends; a signed-in person cannot use another Country that way
    expect(await promos('anon', jp)).toContain(promo);
    expect(await promos('anon', th)).not.toContain(promo);
    expect(await currency('anon', jp)).toBe('JPY');
    expect(await currency('anon', '00000000-0000-0000-0000-0000000000ff')).toBe('THB');
    await pick(ID.custA, th);
    expect(await promos(ID.custA, jp)).not.toContain(promo);
  });
  it('the phone position does not take a person out of the Country they picked, but still works without a pick', async () => {
    const route = (who: string, lat: number, lng: number) => as(db, who, `select public.route_me(${lat}, ${lng})`);
    await finish();
    await pick(ID.custA, jp);
    await route(ID.custA, 13.75, 100.5);
    expect(await currency(ID.custA)).toBe('JPY');
    await route(ID.custB, 13.75, 100.5);
    expect(await currency(ID.custB)).toBe('THB');
  });
  it('offers, Service badges and Offer tags follow the Country a visitor picked, and never another one for a signed-in person', async () => {
    await su(`update offers set discount_price_minor = 20000 where id = '${ID.offerA}'`);
    const read = async (who: string, sent: string) => (await as<{ c: { offer_id: string; category_id: string }[]; s: unknown[]; v: unknown[] }>(db, who,
      `select public.offer_cards(p_country => '${sent}') as c, public.category_offer_percents('${sent}') as s, public.vendor_offer_percents('${sent}') as v`))[0]!;
    const visitor = await read('anon', th);
    expect(visitor.c.map((x) => x.offer_id)).toEqual([ID.offerA]);
    expect(visitor.c[0]!.category_id).toBeTruthy();
    expect([visitor.s.length, visitor.v.length]).toEqual([1, 1]);
    expect(await read('anon', jp)).toEqual({ c: [], s: [], v: [] });
    expect((await read(ID.custA, jp)).c).toHaveLength(1); // still Thailand: the server knows where this person is
  });
  it('an open order must be finished first; staying in the same Country is always fine', async () => {
    expect(await pick(ID.custA, jp)).toEqual({ changed: false, blocked: true });
    expect(await currency(ID.custA)).toBe('THB');
    expect(await pick(ID.custA, th)).toEqual({ changed: false, blocked: false });
  });
  it('only a customer picks, and only a Country with a territory', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_my_country('${jp}')`)).toMatch(/only a customer/);
    expect(await errorOf(db, 'anon', `select public.set_my_country('${jp}')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `select public.set_my_country((select id from countries where code = 'SG'))`)).toMatch(/country not found/);
    expect(await errorOf(db, ID.custA, `update profiles set country_picked = true where id = '${ID.custA}'`)).not.toBeNull();
  });
  it('Banner background: hex only, and only by who may edit the promo', async () => {
    const promo = (await as<{ id: string }>(db, ID.master, `select public.save_promo(null, null, 'Hi', '', 'rewards', null, null, null, 0, true) as id`))[0]!.id;
    expect(await errorOf(db, ID.staffA, `select public.set_promo_background('${promo}', '#FFFFFF')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.master, `select public.set_promo_background('${promo}', 'peach')`)).toMatch(/hex value/);
    expect(await errorOf(db, ID.master, `select public.set_promo_background('${promo}', '#ffcdb4')`)).toBeNull();
    expect((await as<{ background_color: string }>(db, 'anon', 'select background_color from public.my_home_promos()'))[0]!.background_color).toBe('#FFCDB4');
  });
});
