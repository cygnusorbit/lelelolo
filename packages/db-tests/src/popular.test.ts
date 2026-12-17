import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

describe('popular offers and shops with offers', () => {
  it('only services sold at least twice count, counting quantity, never cancelled orders; at most 3, best first', async () => {
    await su(`insert into order_items (order_id, franchise_id, offer_id, title, price_minor, quantity) values
      ('${ID.orderA}','${ID.fA}','${ID.offerA}','Fix tap',30000,3)`);
    await su(`insert into order_items (order_id, franchise_id, offer_id, title, price_minor, quantity) values
      ('${ID.orderA}','${ID.fA}','${ID.offerA2}','Other',100,1)`);
    expect(await as(db, ID.custB, `select * from public.popular_offers('${ID.vendorA}')`)).toEqual([]); // still waiting
    await su(`update orders set status = 'accepted' where id = '${ID.orderA}'`);
    const rows = await as<{ offer_id: string; sold: string }>(db, ID.custB, `select * from public.popular_offers('${ID.vendorA}')`);
    expect(rows.map((r) => r.offer_id)).toEqual([ID.offerA]);
    await su(`update orders set status = 'cancelled' where id = '${ID.orderA}'`);
    expect(await as(db, ID.custB, `select * from public.popular_offers('${ID.vendorA}')`)).toEqual([]);
  });
  it('a shop with a usable coupon is listed; an expired, used-up or switched-off one is not', async () => {
    await su(`insert into vendor_coupons (franchise_id, vendor_id, code, percent_off) values ('${ID.fA}','${ID.vendorA}','HELLO10',10)`);
    expect(await as(db, ID.custB, 'select vendor_id from public.shops_with_offers()')).toEqual([{ vendor_id: ID.vendorA }]);
    await su(`update vendor_coupons set expires_at = now() - interval '1 day'`);
    expect(await as(db, ID.custB, 'select vendor_id from public.shops_with_offers()')).toEqual([]);
    await su(`update vendor_coupons set expires_at = null, max_uses = 1, used_count = 1`);
    expect(await as(db, ID.custB, 'select vendor_id from public.shops_with_offers()')).toEqual([]);
    await su(`update vendor_coupons set max_uses = null, active = false`);
    expect(await as(db, ID.custB, 'select vendor_id from public.shops_with_offers()')).toEqual([]);
  });
});
