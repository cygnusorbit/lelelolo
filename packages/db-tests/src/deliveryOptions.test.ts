import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;
const su = async <T = Record<string, unknown>>(sql: string): Promise<T[]> => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return (await db.query<T>(sql)).rows; };
const product = (x: Record<string, unknown> = {}) => ({ type: 'product', title: 'Rice', priceMinor: 10000, serviceLocation: 'vendor_delivers', paymentMethods: ['cash'], active: true, ...x });
const save = async (o: unknown) => (await as<{ id: string }>(db, ID.vendorA, `select public.save_offer(${q(o)}) as id`))[0]!.id;
const fee = (x: Record<string, unknown> = {}) => ({ currency: 'THB', mode: 'fixed', feeMinor: 4000, ...x });
const setFee = (d: unknown, who: string = ID.vendorA, vendor = 'null') => errorOf(db, who, `select public.set_shop_delivery(${q(d)}, ${vendor})`);
const orderSql = (items: unknown, way = 'delivery', shown: number | null = null, at = '13.7663, 100.5018', coupon: string | null = null) =>
  `select public.place_order('${ID.vendorA}', ${q(items)}, null, 'cash', ${at}, '${way}', ${coupon ? `'${coupon}'` : 'null'}, ${shown ?? 'null'}) as id`;
const order = async (...a: Parameters<typeof orderSql>) => (await su(`select 1`), (await as<{ id: string }>(db, ID.custA, orderSql(...a)))[0]!.id);
const row = async (id: string) => (await su<{ locked_price_minor: number; delivery_fee_minor: number; discount_minor: number; currency: string }>(`select locked_price_minor, delivery_fee_minor, discount_minor, currency from orders where id = '${id}'`))[0]!;
const quote = async (total: number, at = 'null, null') => (await as<{ r: Record<string, unknown> }>(db, 'anon', `select public.delivery_quote('${ID.vendorA}', ${total}, ${at}) as r`))[0]!.r;
const NEAR = '13.7663, 100.5018'; // about 1.1 km north of the shop
const FAR = '13.8463, 100.5018'; // about 10 km
beforeEach(async () => { db = await makeDb(); await su(`update vendors set lat = 13.7563, lng = 100.5018, address = '1 Road' where id = '${ID.vendorA}'`); });

describe('Fixed fee', () => {
  it('is added to a delivery order, kept on its own, and never to a pickup', async () => {
    const id = await save(product());
    expect(await setFee(fee())).toBeNull();
    const items = [{ offer_id: id, quantity: 2 }];
    expect(await row(await order(items, 'delivery', 4000, 'null, null'))).toEqual({ locked_price_minor: 24000, delivery_fee_minor: 4000, discount_minor: 0, currency: 'THB' });
    expect(await row(await order(items, 'pickup'))).toMatchObject({ locked_price_minor: 20000, delivery_fee_minor: 0 });
    expect(await row(await order(items, 'at_my_place'))).toMatchObject({ locked_price_minor: 20000, delivery_fee_minor: 0 });
  });
  it('an order with a fee the customer did not see is refused, and it cannot be changed later', async () => {
    const items = [{ offer_id: await save(product()), quantity: 1 }];
    await setFee(fee());
    expect(await errorOf(db, ID.custA, orderSql(items))).toContain('delivery fee changed');
    expect(await errorOf(db, ID.custA, orderSql(items, 'delivery', 100))).toContain('delivery fee changed');
    expect(await errorOf(db, ID.custA, orderSql(items, 'pickup', 4000))).toContain('delivery fee changed');
    const id = await order(items, 'delivery', 4000);
    expect(await errorOf(db, ID.vendorA, `update orders set delivery_fee_minor = 0 where id = '${id}'`)).toContain('locked');
  });
  it('Free delivery over and Minimum order look at the items before the coupon, and the coupon never lowers the fee', async () => {
    const id = await save(product());
    await setFee(fee({ freeOverMinor: 30000, minOrderMinor: 15000 }));
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, percent_off) values ('${ID.fA}', '${ID.vendorA}', 'HALF', 50)`);
    expect(await quote(10000)).toMatchObject({ status: 'below_minimum', min_order_minor: 15000 });
    expect(await errorOf(db, ID.custA, orderSql([{ offer_id: id, quantity: 1 }], 'delivery', 4000))).toContain('minimum order');
    expect(await row(await order([{ offer_id: id, quantity: 1 }], 'pickup'))).toMatchObject({ locked_price_minor: 10000 });
    expect(await row(await order([{ offer_id: id, quantity: 2 }], 'delivery', 4000, NEAR, 'HALF'))).toMatchObject({ locked_price_minor: 14000, discount_minor: 10000, delivery_fee_minor: 4000 });
    expect(await row(await order([{ offer_id: id, quantity: 3 }], 'delivery', 0, NEAR, 'HALF'))).toMatchObject({ locked_price_minor: 15000, delivery_fee_minor: 0 });
  });
});

describe('By distance', () => {
  it('starting price plus every started km; the place must be shared; not beyond the limit', async () => {
    const items = [{ offer_id: await save(product()), quantity: 1 }];
    await setFee(fee({ mode: 'distance', feeMinor: 2000, perKmMinor: 800, limitM: 5000 }));
    expect(await quote(10000)).toMatchObject({ status: 'share_location', fee_minor: null });
    expect(await quote(10000, NEAR)).toMatchObject({ status: 'ok', fee_minor: 3600 });
    expect(await quote(10000, FAR)).toMatchObject({ status: 'too_far' });
    expect(await errorOf(db, ID.custA, orderSql(items, 'delivery', 0, 'null, null'))).toContain('share your location');
    expect(await errorOf(db, ID.custA, orderSql(items, 'delivery', 10000, FAR))).toContain('outside the delivery distance');
    expect(await row(await order(items, 'delivery', 3600))).toMatchObject({ locked_price_minor: 13600, delivery_fee_minor: 3600 });
  });
  it('needs the shop location', async () => {
    await su(`update vendors set lat = null, lng = null where id = '${ID.vendorA}'`);
    expect(await setFee(fee({ mode: 'distance' }))).toContain('shop location');
  });
});

describe('who sets the delivery fee', () => {
  it('the vendor, unless the franchise switched it off; the franchise and the Master always can', async () => {
    await as(db, ID.staffA, `select public.set_vendors_may_change_delivery('${ID.fA}', false)`);
    expect(await setFee(fee())).toContain('your franchise sets this');
    expect(await setFee(fee({ feeMinor: 5000 }), ID.staffA, `'${ID.vendorA}'`)).toBeNull();
    expect(await setFee(fee({ feeMinor: 6000 }), ID.master, `'${ID.vendorA}'`)).toBeNull();
    expect((await as<{ r: { may_change: boolean; delivery: { fee_minor: number } } }>(db, ID.vendorA, 'select public.my_shop_delivery() as r'))[0]!.r).toMatchObject({ may_change: false, delivery: { fee_minor: 6000 } });
    expect(await su(`select level, before->>'fee_minor' as before, after->>'fee_minor' as after from shop_changes order by created_at`)).toEqual([{ level: 'franchise', before: null, after: '5000' }, { level: 'master', before: '5000', after: '6000' }]);
    expect(await as(db, ID.vendorA, `select title from notifications where title = 'Your delivery fee was changed'`)).toHaveLength(2);
  });
  it('one fee for all shops of the franchise, new shops included, other franchises not', async () => {
    const n = (await as<{ n: number }>(db, ID.staffA, `select public.set_franchise_delivery('${ID.fA}', ${q(fee({ feeMinor: 2500, minOrderMinor: 9000 }))}) as n`))[0]!.n;
    expect(n).toBe(2);
    expect((await su(`select vendor_id from shop_delivery where fee_minor = 2500`)).length).toBe(2);
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_delivery('${ID.fB}', ${q(fee())})`)).toContain('not allowed');
    await su(`insert into vendors (id, franchise_id, shop_name) values ('${ID.custA2}', '${ID.fA}', 'New shop')`);
    expect(await su(`select fee_minor, min_order_minor, currency from shop_delivery where vendor_id = '${ID.custA2}'`)).toEqual([{ fee_minor: 2500, min_order_minor: 9000, currency: 'THB' }]);
  });
  it('others cannot change or read it', async () => {
    await setFee(fee());
    for (const who of [ID.custA, ID.vendorB, ID.vendorA2]) {
      expect(await setFee(fee(), who, `'${ID.vendorA}'`)).toContain('not allowed');
      expect(await as(db, who, `select * from shop_delivery`)).toEqual([]);
    }
    expect(await errorOf(db, ID.vendorA, `update shop_delivery set fee_minor = 0`)).toContain('permission denied');
    for (const bad of [fee({ mode: 'free' }), fee({ feeMinor: -5 }), fee({ limitM: 1 }), fee({ currency: 'USD' })]) expect(await setFee(bad)).not.toBeNull();
  });
  it('after a currency change there is no delivery until the fee is typed again, or the franchise fee for that currency is used', async () => {
    await setFee(fee());
    await as(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD,JPY}')`);
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await quote(1000)).toMatchObject({ status: 'unavailable' });
    expect(await setFee(fee())).toContain('shop currency');
    expect(await setFee(fee({ currency: 'USD', feeMinor: 150 }))).toBeNull();
    expect(await quote(1000)).toMatchObject({ status: 'ok', fee_minor: 150, currency: 'USD' });
    await as(db, ID.staffA, `select public.set_franchise_delivery('${ID.fA}', ${q(fee({ currency: 'JPY', feeMinor: 300 }))})`);
    await as(db, ID.vendorA, `select public.set_shop_currency('JPY')`);
    expect(await quote(1000)).toMatchObject({ status: 'ok', fee_minor: 300, currency: 'JPY' });
  });
});

const SIZE = { title: 'Size', pick: 'one', choices: [{ title: 'Small', extraMinor: 0 }, { title: 'Large', extraMinor: 2000 }] };
const EXTRAS = { title: 'Extras', pick: 'several', choices: [{ title: 'Egg', extraMinor: 1000 }, { title: 'Cheese', extraMinor: 1500, available: false }] };
const choice = async (title: string) => (await su<{ id: string }>(`select id from offer_option_choices where title = '${title}'`))[0]!.id;

describe('Options', () => {
  it('each choice has its own extra price, worked out by the server and kept with the order', async () => {
    const id = await save(product({ options: [SIZE, EXTRAS] }));
    const [small, large, egg] = [await choice('Small'), await choice('Large'), await choice('Egg')];
    const o = await order([{ offer_id: id, quantity: 2, choices: [large, egg] }, { offer_id: id, quantity: 1, choices: [small] }], 'pickup');
    expect(await row(o)).toMatchObject({ locked_price_minor: 36000 });
    expect(await su(`select price_minor, quantity, choices from order_items where order_id = '${o}' order by quantity desc`)).toEqual([
      { price_minor: 13000, quantity: 2, choices: [{ title: 'Large', extra_minor: 2000 }, { title: 'Egg', extra_minor: 1000 }] }, { price_minor: 10000, quantity: 1, choices: [{ title: 'Small', extra_minor: 0 }] }]);
    await save(product({ id, options: [] }));
    expect((await su(`select choices from order_items where order_id = '${o}'`)).length).toBe(2);
    expect(await row(await order([{ offer_id: id, quantity: 1 }], 'pickup'))).toMatchObject({ locked_price_minor: 10000 });
  });
  it('Pick one needs exactly one; sold out, unknown, repeated and foreign choices are refused', async () => {
    const id = await save(product({ options: [SIZE, EXTRAS] }));
    const other = await save(product({ title: 'Soup', options: [{ title: 'Spice', pick: 'several', choices: [{ title: 'Hot', extraMinor: 0 }] }] }));
    const [small, large, cheese, hot] = [await choice('Small'), await choice('Large'), await choice('Cheese'), await choice('Hot')];
    const no = async (choices: string[]) => errorOf(db, ID.custA, orderSql([{ offer_id: id, quantity: 1, choices }], 'pickup'));
    expect(await no([])).toContain('pick one');
    expect(await no([small, large])).toContain('pick one');
    for (const bad of [[small, cheese], [small, small], [small, hot], [small, ID.offerA]]) expect(await no(bad)).toContain('cannot be ordered');
    expect(await errorOf(db, ID.custA, orderSql([{ offer_id: other, quantity: 1, choices: [hot] }], 'pickup'))).toBeNull();
  });
  it('refuses bad options and leaves them alone when they are not sent', async () => {
    const bad = (options: unknown) => errorOf(db, ID.vendorA, `select public.save_offer(${q(product({ options }))})`);
    expect(await bad([{ ...SIZE, title: ' ' }])).toContain('needs a name');
    expect(await bad([{ ...SIZE, choices: [] }])).toContain('1 to 30');
    expect(await bad([{ ...SIZE, pick: 'two' }])).toContain('Pick one');
    expect(await bad([{ ...SIZE, choices: [{ title: 'Small', extraMinor: -1 }] }])).toContain('invalid price');
    expect(await bad([{ ...SIZE, choices: [{ title: 'Small', available: false }] }])).toContain('available');
    const id = await save(product({ options: [SIZE] }));
    await save(product({ id, title: 'Rice bowl' }));
    expect((await su(`select 1 from offer_option_choices`)).length).toBe(2);
    expect(await errorOf(db, ID.vendorA, `delete from offer_option_groups`)).toContain('permission denied');
    expect(await as(db, 'anon', `select title from offer_option_groups`)).toEqual([{ title: 'Size' }]);
  });
  it('after a currency change the extra prices must be typed again with the price', async () => {
    const id = await save(product({ options: [SIZE] }));
    await as(db, ID.master, `select public.set_country_currencies((select id from countries where code = 'TH'), '{THB,USD}')`);
    await as(db, ID.vendorA, `select public.set_shop_currency('USD')`);
    expect(await errorOf(db, ID.vendorA, `select public.save_offer(${q(product({ id, currency: 'USD', priceMinor: 300 }))})`)).toContain('shop currency');
    expect(await errorOf(db, ID.vendorA, `select public.save_offer(${q(product({ id, currency: 'USD', priceMinor: 300, options: [SIZE] }))})`)).toBeNull();
  });
  it('the public shop page shows the delivery settings and the options that can be ordered', async () => {
    await save(product({ options: [SIZE, EXTRAS] }));
    await setFee(fee({ minOrderMinor: 100 }));
    const s = (await as<{ r: { delivery: unknown; offers: { title: string; options: { title: string; choices: unknown[] }[] }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as r`))[0]!.r;
    expect(s.delivery).toEqual({ mode: 'fixed', fee_minor: 4000, per_km_minor: 0, free_over_minor: null, limit_m: null, min_order_minor: 100 });
    expect(s.offers.find((o) => o.title === 'Rice')!.options.map((g) => [g.title, g.choices.length])).toEqual([['Size', 2], ['Extras', 1]]);
  });
});
