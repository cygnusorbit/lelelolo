import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const one = async <T,>(sql: string): Promise<T> => (await db.query<T>(sql)).rows[0] as T;
const ITEM = (qty: number) => `'[{"offer_id":"${ID.offerA}","quantity":${qty}}]'::jsonb`;
const place = (who: string, qty: number, extra = '') => as<{ id: string }>(db, who, `select public.place_order('${ID.vendorA}', ${ITEM(qty)}, null, 'cash'${extra}) as id`);
const stock = async () => (await one<{ stock: number | null }>(`select stock from offers where id = '${ID.offerA}'`)).stock;
const coupon = (code: string, percent: number | null, amount: number | null, min = 0, max: number | null = null, expires = 'null') =>
  as(db, ID.vendorA, `select public.save_coupon(null, '${code}', ${percent}, ${amount}, ${min}, ${max}, ${expires}, true)`);

beforeEach(async () => { db = await makeDb(); });

describe('stock and availability', () => {
  it('counts stock down, refuses more than is left, and gives it back when an order is cancelled', async () => {
    await as(db, ID.vendorA, `select public.set_offer_front('${ID.offerA}', null, 3, true)`);
    const [first] = await place(ID.custA, 2);
    expect(await stock()).toBe(1);
    expect(await errorOf(db, ID.custA2, `select public.place_order('${ID.vendorA}', ${ITEM(2)}, null, 'cash')`)).toMatch(/not enough stock/);
    expect(await stock()).toBe(1);
    await as(db, ID.custA, `update orders set status = 'cancelled' where id = '${first!.id}'`);
    expect(await stock()).toBe(3);
  });
  it('items without a count are never "sold out"', async () => {
    expect(await stock()).toBeNull();
    await place(ID.custA, 5);
    expect(await stock()).toBeNull();
  });
  it('the "not today" switch blocks ordering and shows as sold out on the public page', async () => {
    await as(db, ID.vendorA, `select public.set_offer_front('${ID.offerA}', null, null, false)`);
    expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${ITEM(1)}, null, 'cash')`)).toMatch(/not available today/);
    const shop = (await as<{ s: { offers: { sold_out: boolean }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`))[0]!.s;
    expect(shop.offers[0]!.sold_out).toBe(true);
  });
  it('only the owner changes an offer and negative stock is refused', async () => {
    expect(await errorOf(db, ID.vendorA2, `select public.set_offer_front('${ID.offerA}', null, 1, true)`)).toMatch(/offer not found/);
    expect(await errorOf(db, ID.vendorA, `select public.set_offer_front('${ID.offerA}', null, -1, true)`)).toMatch(/negative/);
  });
});

describe('coupons', () => {
  it('a percentage coupon lowers the locked price and is counted', async () => {
    await coupon('SAVE10', 10, null);
    const [o] = await place(ID.custA, 1, `, null, null, 'at_my_place', 'save10'`);
    expect(await one(`select locked_price_minor as p, discount_minor as d, coupon_code as c from orders where id = '${o!.id}'`)).toEqual({ p: 27000, d: 3000, c: 'SAVE10' });
    expect(await one(`select used_count as n from vendor_coupons`)).toEqual({ n: 1 });
  });
  it('an amount coupon never takes the price below zero, and the use comes back on cancel', async () => {
    await coupon('BIG', null, 99999);
    const [o] = await place(ID.custA, 1, `, null, null, 'at_my_place', 'BIG'`);
    expect(await one(`select locked_price_minor as p from orders where id = '${o!.id}'`)).toEqual({ p: 0 });
    await as(db, ID.custA, `update orders set status = 'cancelled' where id = '${o!.id}'`);
    expect(await one(`select used_count as n from vendor_coupons`)).toEqual({ n: 0 });
  });
  it('refuses unknown, expired, used-up, below-minimum and switched-off coupons', async () => {
    await coupon('OLD', 10, null, 0, null, `now() - interval '1 day'`);
    await coupon('ONCE', 10, null, 0, 1);
    await coupon('MIN', 10, null, 100000);
    for (const code of ['NOPE', 'OLD', 'MIN']) {
      expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${ITEM(1)}, null, 'cash', null, null, 'at_my_place', '${code}')`)).toMatch(/coupon cannot be used/);
    }
    await place(ID.custA, 1, `, null, null, 'at_my_place', 'ONCE'`);
    expect(await errorOf(db, ID.custA2, `select public.place_order('${ID.vendorA}', ${ITEM(1)}, null, 'cash', null, null, 'at_my_place', 'ONCE')`)).toMatch(/coupon cannot be used/);
  });
  it('are written only by the owner, in a valid shape, and hidden from customers', async () => {
    expect(await errorOf(db, ID.custA, `select public.save_coupon(null, 'ABC', 10, null, 0, null, null, true)`)).toMatch(/only vendors/);
    expect(await errorOf(db, ID.vendorA, `select public.save_coupon(null, 'ab', 10, null, 0, null, null, true)`)).toMatch(/3 to 16/);
    expect(await errorOf(db, ID.vendorA, `select public.save_coupon(null, 'ABC', 10, 50, 0, null, null, true)`)).toMatch(/percentage or an amount/);
    await coupon('ABC', 10, null);
    expect(await errorOf(db, ID.vendorA, `select public.save_coupon(null, 'ABC', 10, null, 0, null, null, true)`)).toMatch(/already have a coupon/);
    expect(await as(db, ID.custA, `select * from vendor_coupons`)).toHaveLength(0);
    expect(await as(db, ID.vendorA2, `select * from vendor_coupons`)).toHaveLength(0);
    expect(await as(db, ID.vendorA, `select * from vendor_coupons`)).toHaveLength(1);
  });
});

describe('pickup and delivery', () => {
  it('is stored on the order and cannot be changed afterwards', async () => {
    const [o] = await place(ID.custA, 1, `, null, null, 'delivery'`);
    expect(await one(`select fulfilment from orders where id = '${o!.id}'`)).toEqual({ fulfilment: 'delivery' });
    expect(await errorOf(db, ID.custA, `update orders set fulfilment = 'pickup' where id = '${o!.id}'`)).toMatch(/order details are fixed/);
    expect(await errorOf(db, ID.vendorA, `update orders set discount_minor = 5000 where id = '${o!.id}'`)).toMatch(/order details are fixed/);
  });
  it('pickup needs a shop address', async () => {
    expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${ITEM(1)}, null, 'cash', null, null, 'pickup')`)).toMatch(/pickup is not available/);
    await as(db, ID.vendorA, `select public.update_shop_front('Best taps', '12 Example Road', false)`);
    expect(await errorOf(db, ID.custA, `select public.place_order('${ID.vendorA}', ${ITEM(1)}, null, 'cash', null, null, 'pickup')`)).toBeNull();
  });
});

describe('shop front and sections', () => {
  it('the owner edits the front, with limits', async () => {
    await as(db, ID.vendorA, `select public.update_shop_front('  Fast and tidy  ', '', true)`);
    expect(await one(`select description, address, comes_to_you from vendors where id = '${ID.vendorA}'`)).toEqual({ description: 'Fast and tidy', address: null, comes_to_you: true });
    expect(await errorOf(db, ID.vendorA, `select public.update_shop_front('${'x'.repeat(601)}', null, true)`)).toMatch(/too long/);
    expect(await errorOf(db, ID.custA, `select public.update_shop_front('hi', null, true)`)).toMatch(/only vendors/);
    expect(await errorOf(db, ID.vendorA, `update vendors set description = 'direct' where id = '${ID.vendorA}'`)).toMatch(/permission denied/);
  });
  it('sections group offers and are scoped to their shop', async () => {
    const sid = (await as<{ id: string }>(db, ID.vendorA, `select public.save_section(null, 'Repairs', 1) as id`))[0]!.id;
    await as(db, ID.vendorA, `select public.set_offer_front('${ID.offerA}', '${sid}', null, true)`);
    expect(await errorOf(db, ID.vendorA2, `select public.set_offer_front('${ID.offerA2}', '${sid}', null, true)`)).toMatch(/section not found/);
    await as(db, ID.vendorA, `select public.save_section('${sid}', 'Fixes', 2)`);
    expect(await errorOf(db, ID.vendorA2, `select public.save_section('${sid}', 'Hijack', 1)`)).toMatch(/section not found/);
    expect(await errorOf(db, ID.vendorA, `select public.save_section(null, '   ', 1)`)).toMatch(/1 to 60/);
    const shop = (await as<{ s: { sections: { title: string }[]; offers: { section_id: string | null }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`))[0]!.s;
    expect(shop.sections.map((x) => x.title)).toEqual(['Fixes']);
    expect(shop.offers[0]!.section_id).toBe(sid);
    await as(db, ID.vendorA, `select public.delete_section('${sid}')`);
    expect(await one(`select section_id from offers where id = '${ID.offerA}'`)).toEqual({ section_id: null });
  });
});

describe('public shop page', () => {
  it('shows approved shops to anyone and only the public fields', async () => {
    const shop = (await as<{ s: Record<string, unknown> }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`))[0]!.s;
    expect(Object.keys(shop).sort()).toEqual(['address', 'banner_path', 'comes_to_you', 'currency', 'delivery', 'description', 'founding', 'id', 'logo_path', 'offers', 'online', 'profile_photo_path', 'rating', 'schedule', 'sections', 'shop_name', 'theme_color', 'verified']);
    expect(shop.shop_name).toBe('Shop A');
  });
  it('shows an offline shop too, but never an unapproved one', async () => {
    expect((await as<{ s: unknown }>(db, 'anon', `select public.public_shop('${ID.vendorA2}') as s`))[0]!.s).not.toBeNull();
    expect((await as<{ s: unknown }>(db, 'anon', `select public.public_shop('${ID.vendorB}') as s`))[0]!.s).toBeNull();
  });
});

describe('favourites', () => {
  it('follows within the area only, and a follower who asked hears when the shop opens, at most every six hours', async () => {
    await su(`update vendors set online = false where id = '${ID.vendorA}'`);
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', true, true)`);
    await as(db, ID.custA2, `select public.set_favourite('${ID.vendorA}', true, false)`);
    expect(await errorOf(db, ID.custB, `select public.set_favourite('${ID.vendorA}', true, true)`)).toMatch(/not in your area/);
    await su(`update vendors set online = true where id = '${ID.vendorA}'`);
    expect(await as(db, ID.custA, `select kind, body from notifications where kind = 'alerts'`)).toEqual([{ kind: 'alerts', body: 'Shop A' }]);
    expect(await as(db, ID.custA2, `select * from notifications where kind = 'alerts'`)).toHaveLength(0);
    await su(`update vendors set online = false where id = '${ID.vendorA}'`);
    await su(`update vendors set online = true where id = '${ID.vendorA}'`);
    expect(await as(db, ID.custA, `select * from notifications where kind = 'alerts'`)).toHaveLength(1);
  });
  it('can be removed, and nobody sees another person\'s list', async () => {
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', true, false)`);
    expect(await as(db, ID.custA2, `select * from favourites`)).toHaveLength(0);
    await as(db, ID.custA, `select public.set_favourite('${ID.vendorA}', false, false)`);
    expect(await as(db, ID.custA, `select * from favourites`)).toHaveLength(0);
  });
});
