import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

const CAT = '00000000-0000-4000-8000-000000000101';
const hours = [{ weekday: 1, start: '09:00', end: '17:00' }];
const offer = (extra: Record<string, unknown> = {}) => ({ title: 'Fix tap', priceMinor: 35000, priceIsFrom: false, durationMinutes: 60, serviceLocation: 'at_customer', paymentMethods: ['cash'], active: true, ...extra });
const shop = (o: Record<string, unknown>) => ({ shopName: 'New Shop', categoryId: CAT, lat: 13.75, lng: 100.5, schedule: hours, offers: [o] });
const q = (v: unknown) => `'${JSON.stringify(v).replace(/'/g, "''")}'::jsonb`;
const save = (who: string, o: Record<string, unknown>) => as(db, who, `select public.save_vendor_shop(${q(shop(o))})`);
const today = `(now() at time zone 'Asia/Bangkok')::date`;
const one = `'[{"offer_id":"${ID.offerA}","quantity":2}]'::jsonb`;
const order = async () => {
  const [r] = await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', ${one}, null, 'cash') as id`);
  const o = (await db.query<{ locked_price_minor: number }>(`select locked_price_minor from orders where id = '${r!.id}'`)).rows[0]!;
  const i = (await db.query<{ price_minor: number; normal_price_minor: number }>(`select price_minor, normal_price_minor from order_items where order_id = '${r!.id}'`)).rows[0]!;
  return { total: o.locked_price_minor, line: i };
};

describe('discount price', () => {
  it('the database refuses a discount that is not below the normal price', async () => {
    expect(await errorOf(db, ID.master, `update offers set discount_price_minor = 30000 where id = '${ID.offerA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update offers set discount_price_minor = 31000 where id = '${ID.offerA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update offers set discount_ends_on = '2030-01-01' where id = '${ID.offerA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `update offers set discount_price_minor = 20000 where id = '${ID.offerA}'`)).toBeNull();
  });
  it('a Vendor saves a discount with an end day; bad pairs are refused with a clear message', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountPriceMinor: 35000 })))})`)).toContain('below the normal price');
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountPriceMinor: 'abc' })))})`)).toContain('invalid discount price');
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountEndsOn: '2030-01-01' })))})`)).toContain('needs a discount price');
    expect(await errorOf(db, ID.vendorA, `select public.save_vendor_shop(${q(shop(offer({ discountPriceMinor: 20000, discountEndsOn: '1 Jan' })))})`)).toContain('invalid discount end date');
    await save(ID.vendorA, offer({ discountPriceMinor: 20000, discountEndsOn: '2030-01-01' }));
    const row = (await db.query<{ discount_price_minor: number; discount_ends_on: string }>(`select discount_price_minor, to_char(discount_ends_on, 'YYYY-MM-DD') as discount_ends_on from offers where vendor_id = '${ID.vendorA}' and active`)).rows[0]!;
    expect(row).toEqual({ discount_price_minor: 20000, discount_ends_on: '2030-01-01' });
    await save(ID.vendorA, offer());
    const gone = (await db.query<{ discount_price_minor: number | null }>(`select discount_price_minor from offers where vendor_id = '${ID.vendorA}' and active`)).rows[0]!;
    expect(gone.discount_price_minor).toBeNull();
  });
  it('an order charges the discount and keeps the normal price on its line', async () => {
    expect(await order()).toEqual({ total: 60000, line: { price_minor: 30000, normal_price_minor: 30000 } });
    await su(`update offers set discount_price_minor = 20000 where id = '${ID.offerA}'`);
    expect(await order()).toEqual({ total: 40000, line: { price_minor: 20000, normal_price_minor: 30000 } });
  });
  it('a discount lasts through its last day in the territory time zone, then the normal price returns', async () => {
    await su(`update offers set discount_price_minor = 20000, discount_ends_on = ${today} where id = '${ID.offerA}'`);
    expect((await order()).total).toBe(40000);
    await su(`update offers set discount_ends_on = ${today} - 1 where id = '${ID.offerA}'`);
    expect((await order()).total).toBe(60000);
  });
  it('the shop page shows the normal price, the live discount and the percent saved', async () => {
    const offers = async () => (await as<{ r: { offers: { price_minor: number; discount_price_minor: number | null; discount_percent: number | null; discount_ends_on: string | null }[] } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as r`))[0]!.r.offers;
    await su(`update offers set discount_price_minor = 20000, discount_ends_on = ${today} + 3 where id = '${ID.offerA}'`);
    const live = (await offers()).find((o) => o.price_minor === 30000)!;
    expect(live).toMatchObject({ price_minor: 30000, discount_price_minor: 20000, discount_percent: 33 });
    expect(live.discount_ends_on).not.toBeNull();
    await su(`update offers set discount_ends_on = ${today} - 1 where id = '${ID.offerA}'`);
    expect((await offers()).find((o) => o.price_minor === 30000)).toMatchObject({ discount_price_minor: null, discount_percent: null, discount_ends_on: null });
  });
});
