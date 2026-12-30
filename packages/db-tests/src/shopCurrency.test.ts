import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { currencyDigits } from '../../types/src/money';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async <T = Record<string, unknown>>(sql: string): Promise<T[]> => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return (await db.query<T>(sql)).rows; };
const offerCurrencies = async (codes: string) => as(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{${codes}}')`);
const shop = async (id: string = ID.vendorA) => (await su<{ currency: string }>(`select currency from vendors where id = '${id}'`))[0]!.currency;
const product = '"type":"product","title":"Paint","serviceLocation":"vendor_delivers","paymentMethods":["cash"]';
const save = (extra: string, price = 900) => `select public.save_offer('{${product},"priceMinor":${price}${extra}}'::jsonb) as r`;
const items = async () => su<{ id: string; active: boolean; currency: string; price_minor: number }>(`select id, active, currency, price_minor from offers where vendor_id = '${ID.vendorA}' and removed_at is null order by title`);
beforeEach(async () => { db = await makeDb(); });

describe('who may choose the currency', () => {
  it('the Master offers currencies in a Country; the default is always one of them', async () => {
    expect(await errorOf(db, ID.staffA, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD}')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{USD}')`)).toContain('always offered');
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,usd}')`)).toContain('three capital letters');
    await offerCurrencies('THB,USD,JPY');
    expect(await as(db, 'anon', `select currency from country_currencies order by position`)).toEqual([{ currency: 'THB' }, { currency: 'USD' }, { currency: 'JPY' }]);
  });
  it('a vendor picks from the offered ones, unless the franchise switched that off; staff and the Master still can', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_currency('USD')`)).toContain('not offered');
    await offerCurrencies('THB,USD,JPY');
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await shop()).toBe('USD');
    await as(db, ID.staffA, `select public.set_franchise_currency('${ID.fA}', 'JPY', false)`);
    expect(await shop()).toBe('USD');
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_currency('THB')`)).toContain('your franchise sets this');
    await as(db, ID.staffA, `select public.set_shop_currency('JPY', '${ID.vendorA}')`);
    expect(await shop()).toBe('JPY');
    await as(db, ID.master, `select public.set_shop_currency('THB', '${ID.vendorA}')`);
    expect(await shop()).toBe('THB');
    expect(await su(`select level, before, after from shop_changes order by created_at`)).toEqual([
      { level: 'vendor', before: 'THB', after: 'USD' }, { level: 'franchise', before: 'USD', after: 'JPY' }, { level: 'master', before: 'JPY', after: 'THB' }]);
    expect(await as(db, ID.vendorA, `select title from notifications where title = 'Your shop currency was changed'`)).toHaveLength(2);
  });
  it('nobody else can change it, not even by writing to the tables', async () => {
    await offerCurrencies('THB,USD');
    for (const who of [ID.custA, ID.vendorB, ID.vendorA2]) expect(await errorOf(db, who, `select public.set_shop_currency('USD', '${ID.vendorA}')`)).toContain('not allowed');
    expect(await errorOf(db, 'anon', `select public.set_shop_currency('USD', '${ID.vendorA}')`)).toContain('permission denied');
    expect(await errorOf(db, ID.vendorA, `update vendors set currency = 'USD' where id = '${ID.vendorA}'`)).toContain('permission denied');
    expect(await errorOf(db, ID.vendorA, `select public.set_franchise_currency('${ID.fA}', 'USD', true)`)).toContain('not allowed');
    expect(await errorOf(db, ID.vendorA, `insert into exchange_rates (currency, per_usd) values ('THB', 1)`)).toContain('permission denied');
    expect(await errorOf(db, ID.staffA, `select public.set_exchange_rate('THB', 35)`)).toContain('only the master');
  });
  it('a currency that is in use cannot be taken away', async () => {
    await offerCurrencies('THB,USD,JPY');
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,JPY}')`)).toContain('shops still use USD');
    await as(db, ID.staffA, `select public.set_franchise_currency('${ID.fA}', 'JPY', true)`);
    expect(await errorOf(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD}')`)).toContain('still uses JPY');
  });
  it('the vendor app is told the currency, the choices and whether it may change', async () => {
    await offerCurrencies('THB,USD');
    expect((await as<{ r: unknown }>(db, ID.vendorA, `select public.my_shop_currency() as r`))[0]!.r).toEqual({ currency: 'THB', may_change: true, offered: ['THB', 'USD'] });
  });
  it('a territory moved to another Country: shops without items follow, a shop with items keeps its currency', async () => {
    await su(`delete from offers where vendor_id = '${ID.vendorB}'`);
    await as(db, ID.vendorA, save(''));
    await su(`insert into countries (code, name_en, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('JP', 'Japan', 'JPY', 'en', 'Asia/Tokyo', '+81', 'ymd', 'km')`);
    await su(`update franchises set country_id = (select id from countries where code = 'JP')`);
    expect(await shop(ID.vendorB)).toBe('JPY');
    expect(await shop(ID.vendorA)).toBe('THB');
  });
});

describe('changing the currency never converts a price', () => {
  it('items are hidden until each new price is saved, and an old price is refused', async () => {
    await offerCurrencies('THB,USD');
    await su(`delete from offers where vendor_id = '${ID.vendorA}'`);
    await as(db, ID.vendorA, save(''));
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    const before = (await items())[0]!;
    expect(before).toMatchObject({ active: false, currency: 'THB', price_minor: 900 });
    expect(await errorOf(db, ID.vendorA, save(`,"id":"${before.id}"`))).toContain('price in the shop currency');
    expect(await errorOf(db, ID.vendorA, save(`,"id":"${before.id}","currency":"THB"`))).toContain('price in the shop currency');
    expect(await errorOf(db, ID.vendorA, `update offers set active = true where id = '${before.id}'`)).not.toBeNull();
    await as(db, ID.vendorA, save(`,"id":"${before.id}","currency":"USD"`, 25));
    expect((await items())[0]).toMatchObject({ active: true, currency: 'USD', price_minor: 25 });
  });
  it('going back to the old currency keeps the old prices valid', async () => {
    await offerCurrencies('THB,USD');
    await as(db, ID.vendorA, save(''));
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    await as(db, ID.vendorA, `select public.set_shop_currency('THB')`);
    const x = (await items()).find((i) => i.price_minor === 900)!;
    expect(x.active).toBe(false);
    await as(db, ID.vendorA, save(`,"id":"${x.id}"`));
    expect((await items()).find((i) => i.id === x.id)!.active).toBe(true);
  });
  it('past orders keep their currency, new ones take the shop currency', async () => {
    await offerCurrencies('THB,JPY');
    await as(db, ID.vendorA, `select public.set_shop_currency('JPY')`);
    expect((await su<{ currency: string }>(`select currency from orders where id = '${ID.orderA}'`))[0]!.currency).toBe('THB');
    await as(db, ID.vendorA, save(',"currency":"JPY"'));
    const id = (await items()).find((i) => i.active)!.id;
    await as(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${id}","quantity":1}]'::jsonb, null, 'cash')`);
    expect(await errorOf(db, ID.vendorA, `update orders set currency = 'USD' where id = '${ID.orderA}'`)).toContain('locked');
    expect(await su(`select currency, locked_price_minor from orders where id <> '${ID.orderA}' and vendor_id = '${ID.vendorA}'`)).toEqual([{ currency: 'JPY', locked_price_minor: 900 }]);
  });
  it('a coupon with an amount stops, a percent coupon goes on', async () => {
    await offerCurrencies('THB,USD');
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, amount_off_minor) values ('${ID.fA}', '${ID.vendorA}', 'FIFTY', 5000)`);
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, percent_off) values ('${ID.fA}', '${ID.vendorA}', 'TEN', 10)`);
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await su(`select code, active, currency from vendor_coupons order by code`)).toEqual([{ code: 'FIFTY', active: false, currency: 'THB' }, { code: 'TEN', active: true, currency: 'USD' }]);
    await expect(su(`update vendor_coupons set active = true where code = 'FIFTY'`)).rejects.toThrow('another currency');
  });
});

describe('exchange rates only compare', () => {
  it('converts with the decimals of each currency, and says nothing without a rate', async () => {
    const conv = async (n: number, a: string, b: string) => (await su<{ r: string | null }>(`select app.convert_minor(${n}, '${a}', '${b}')::text as r`))[0]!.r;
    expect(await conv(100, 'THB', 'THB')).toBe('100');
    expect(await conv(100, 'THB', 'USD')).toBeNull();
    await as(db, ID.master, `select public.set_exchange_rate('THB', 32)`);
    await as(db, ID.master, `select public.set_exchange_rate('JPY', 160)`);
    expect(await conv(3200, 'THB', 'USD')).toBe('100');
    expect(await conv(3200, 'THB', 'JPY')).toBe('160');
    expect(await conv(160, 'JPY', 'THB')).toBe('3200');
    await as(db, ID.master, `select public.set_exchange_rate('JPY', null)`);
    expect(await conv(3200, 'THB', 'JPY')).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_exchange_rate('THB', 0)`)).toContain('above zero');
    expect(await errorOf(db, ID.master, `select public.set_exchange_rate('USD', 2)`)).toContain('base');
  });
  it('knows the same decimals as the apps', async () => {
    const codes = Intl.supportedValuesOf('currency');
    const rows = await su<{ c: string; d: number }>(`select c, app.currency_digits(c) as d from unnest('{${codes.join(',')}}'::text[]) c`);
    for (const r of rows) expect(r.d, r.c).toBe(currencyDigits(r.c));
  });
});

describe('totals per currency are never added together', () => {
  it('earnings, customers and the franchise numbers list each currency', async () => {
    await offerCurrencies('THB,USD');
    await su(`alter table orders disable trigger user`);
    await su(`update orders set status = 'done' where id = '${ID.orderA}'`);
    await su(`insert into orders (franchise_id, customer_id, vendor_id, status, locked_price_minor, payment_method, currency) values ('${ID.fA}', '${ID.custA}', '${ID.vendorA}', 'done', 700, 'cash', 'USD'), ('${ID.fA}', '${ID.custA}', '${ID.vendorA}', 'done', 300, 'cash', 'USD')`);
    await su(`alter table orders enable trigger user`);
    const thb = (await su<{ a: number }>(`select locked_price_minor + approved_extras_minor as a from orders where id = '${ID.orderA}'`))[0]!.a;
    const both = [{ currency: 'USD', amount_minor: 1000 }, { currency: 'THB', amount_minor: thb }];
    const e = (await as<{ r: { currency: string; today: unknown; total: { jobs: number; amounts: unknown } } }>(db, ID.vendorA, `select public.my_earnings() as r`))[0]!.r;
    expect(e.currency).toBe('THB');
    expect(e.total).toEqual({ jobs: 3, amounts: both });
    expect((await as<{ r: Array<{ spent: unknown }> }>(db, ID.vendorA, `select public.my_customers() as r`))[0]!.r[0]!.spent).toEqual(both);
    expect((await as<{ gross_done_30d: unknown }>(db, ID.staffA, `select gross_done_30d from public.franchise_stats('${ID.fA}')`))[0]!.gross_done_30d).toEqual(both);
  });
  it('no finished orders gives an empty list', async () => {
    const e = (await as<{ r: { total: unknown } }>(db, ID.vendorB, `select public.my_earnings() as r`))[0]!.r;
    expect(e.total).toEqual({ jobs: 0, amounts: [] });
  });
});
