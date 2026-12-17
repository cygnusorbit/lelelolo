import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

type Check = { allowed: boolean; reason?: string; vendor_lat?: number; vendor_lng?: number };
const check = async (who: string, order: string) => (await as<{ r: Check }>(db, who, `select public.road_route_check('${order}') as r`))[0]!.r;
const onTheWay = async (): Promise<string> => {
  await su(`update countries set road_route_enabled = true`);
  const id = (await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status) values ('${ID.fA}','${ID.custA}','${ID.vendorA}',1000,'on_the_way') returning id`)).rows[0]!.id;
  await su(`insert into vendor_live_location (order_id, lat, lng) values ('${id}', 13.75, 100.5)`);
  return id;
};

describe('road route check', () => {
  it('is off until the Master switches it on', async () => {
    const id = await onTheWay();
    await su(`update countries set road_route_enabled = false`);
    expect(await check(ID.custA, id)).toEqual({ allowed: false, reason: 'switched_off' });
  });
  it('gives the Vendor position to the Customer who owns the order while it is On my way', async () => {
    const id = await onTheWay();
    expect(await check(ID.custA, id)).toEqual({ allowed: true, vendor_lat: 13.75, vendor_lng: 100.5 });
  });
  it('refuses another Customer, the Vendor, the Master and a signed-out caller', async () => {
    const id = await onTheWay();
    expect(await check(ID.custA2, id)).toEqual({ allowed: false, reason: 'not_found' });
    expect(await check(ID.vendorA, id)).toEqual({ allowed: false, reason: 'not_found' });
    expect(await check(ID.master, id)).toEqual({ allowed: false, reason: 'not_found' });
    expect(await errorOf(db, 'anon', `select public.road_route_check('${id}')`)).toBeTruthy();
  });
  it('refuses once the order is no longer On my way, or has no position yet', async () => {
    const id = await onTheWay();
    await su(`delete from vendor_live_location where order_id = '${id}'`);
    expect(await check(ID.custA, id)).toEqual({ allowed: false, reason: 'no_position' });
    await su(`update orders set status = 'arrived' where id = '${id}'`);
    expect(await check(ID.custA, id)).toEqual({ allowed: false, reason: 'not_on_the_way' });
  });
  it('stops at the Country daily limit and counts per person', async () => {
    const id = await onTheWay();
    await su(`update countries set road_route_limit = 2`);
    expect((await check(ID.custA, id)).allowed).toBe(true);
    expect((await check(ID.custA, id)).allowed).toBe(true);
    expect(await check(ID.custA, id)).toEqual({ allowed: false, reason: 'limit_reached' });
    const n = (await db.query<{ n: number }>(`select n from road_route_usage where user_id = '${ID.custA}'`)).rows;
    expect(n).toEqual([{ n: 2 }]);
  });
  it('keeps the usage table closed to everyone', async () => {
    const id = await onTheWay();
    await check(ID.custA, id);
    expect(await errorOf(db, ID.custA, 'select * from road_route_usage')).toMatch(/permission denied/);
  });
});
