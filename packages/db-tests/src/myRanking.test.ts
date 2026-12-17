import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
beforeEach(async () => { db = await makeDb(); });

type Mine = { ranked: boolean; score: number; place: number; of: number; top_rated: boolean; pinned: boolean; sponsored: boolean; done: number; cancelled: number; completed_cap: number; points: Record<string, number> };
const mine = async (who: string) => (await as<{ r: Mine }>(db, who, 'select public.my_ranking() as r'))[0]!.r;
const order = (vendor: string, status: string, n: number) => su(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status, proof_photo_count) select '${ID.fA}','${ID.custA}','${vendor}',1000,'${status}',1 from generate_series(1, ${n})`);

describe('my ranking', () => {
  it('shows a Vendor their own score, and the parts add up to it', async () => {
    await order(ID.vendorA, 'done', 5);
    await order(ID.vendorA, 'cancelled', 5);
    const r = await mine(ID.vendorA);
    expect(r.ranked).toBe(true);
    expect(r.done).toBe(5);
    expect(r.cancelled).toBe(5);
    const sum = Object.values(r.points).reduce((a, b) => a + b, 0);
    expect(Math.abs(sum - r.score)).toBeLessThan(0.3); // each part is rounded to 0.1
    expect(r.points.cancellations).toBeLessThan(0);
    const ranks = (await as<{ r: { id: string; score: number }[] }>(db, ID.custA, 'select public.search_ranks() as r'))[0]!.r;
    expect(ranks.find((x) => x.id === ID.vendorA)!.score).toBe(r.score); // the same score the Recommended sort uses
  });
  it('gives a place among the Vendors of the same service in the same territory', async () => {
    await order(ID.vendorA, 'done', 10);
    const a = await mine(ID.vendorA);
    const a2 = await mine(ID.vendorA2);
    expect(a).toMatchObject({ place: 1, of: 2 });
    expect(a2).toMatchObject({ place: 2, of: 2 });
  });
  it('shows the status: pinned and sponsored', async () => {
    expect(await mine(ID.vendorA)).toMatchObject({ pinned: false, sponsored: false });
    await su(`insert into vendor_pins (vendor_id, pinned_by) values ('${ID.vendorA}', '${ID.master}')`);
    expect((await mine(ID.vendorA)).pinned).toBe(true);
    await su(`insert into sponsored_vendors (vendor_id, starts_at, created_by) values ('${ID.vendorA2}', now() - interval '1 day', '${ID.master}')`);
    expect((await mine(ID.vendorA2)).sponsored).toBe(true);
  });
  it('says not ranked yet for a shop that is not approved, and refuses everyone who is not a Vendor', async () => {
    expect(await mine(ID.vendorB)).toEqual({ ranked: false });
    expect(await errorOf(db, ID.custA, 'select public.my_ranking()')).toContain('only a vendor');
    expect(await errorOf(db, ID.master, 'select public.my_ranking()')).toContain('only a vendor');
    expect(await errorOf(db, 'anon', 'select public.my_ranking()')).not.toBeNull();
  });
  it('a Vendor sees only their own numbers: the answer holds no other Vendor', async () => {
    const r = await as<{ r: Record<string, unknown> }>(db, ID.vendorA, 'select public.my_ranking() as r');
    expect(JSON.stringify(r[0]!.r)).not.toContain(ID.vendorA2);
    expect(Object.keys(r[0]!.r)).not.toContain('shop_name');
  });
});
