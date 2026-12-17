import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const ranks = async () => (await as<{ r: { id: string; score: number; pinned: boolean }[] }>(db, ID.custA, 'select public.search_ranks() as r'))[0]!.r;
const setSettings = (stars: number, completed: number, cancel: number, bonus: number, maxPins: number) =>
  errorOf(db, ID.master, `select public.set_ranking_settings(${stars}, ${completed}, ${cancel}, ${bonus}, 30, 50, ${maxPins})`);
const order = (status: string, n: number) => su(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status, proof_photo_count) select '${ID.fA}','${ID.custA}','${ID.vendorA}',1000,'${status}',1 from generate_series(1, ${n})`);

beforeEach(async () => { db = await makeDb(); });

describe('vendor ranking', () => {
  it('scores finished jobs up and cancellations down, and only lists approved published shops', async () => {
    expect(await setSettings(50, 30, 20, 0, 5)).toBeNull();
    const base = (await ranks()).find((x) => x.id === ID.vendorA)!.score;
    await order('done', 5);
    const more = (await ranks()).find((x) => x.id === ID.vendorA)!.score;
    expect(more).toBeGreaterThan(base);
    await order('cancelled', 5);
    expect((await ranks()).find((x) => x.id === ID.vendorA)!.score).toBeLessThan(more);
    expect((await ranks()).some((x) => x.id === ID.vendorB)).toBe(false);
  });
  it('gives a new vendor a bonus that the master controls', async () => {
    await setSettings(50, 30, 20, 0, 5);
    const without = (await ranks()).find((x) => x.id === ID.vendorA)!.score;
    await setSettings(50, 30, 20, 10, 5);
    expect((await ranks()).find((x) => x.id === ID.vendorA)!.score).toBe(without + 10);
  });
  it('only the master pins, the limit holds, and every change is logged', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_vendor_pin('${ID.vendorA}', true)`)).toContain('only the master');
    expect(await errorOf(db, ID.custA, `select public.set_ranking_settings(1,1,1,1,1,1,1)`)).toContain('only the master');
    await setSettings(50, 30, 20, 0, 1);
    expect(await errorOf(db, ID.master, `select public.set_vendor_pin('${ID.vendorA}', true)`)).toBeNull();
    expect((await ranks()).find((x) => x.id === ID.vendorA)!.pinned).toBe(true);
    expect(await errorOf(db, ID.master, `select public.set_vendor_pin('${ID.vendorA2}', true)`)).toContain('pin limit reached');
    expect(await errorOf(db, ID.master, `select public.set_vendor_pin('${ID.vendorB}', true)`)).toContain('vendor not found');
    expect(await errorOf(db, ID.master, `select public.set_vendor_pin('${ID.vendorA}', false)`)).toBeNull();
    expect((await ranks()).some((x) => x.pinned)).toBe(false);
    const log = await as<{ action: string }>(db, ID.master, `select action from ranking_log order by created_at, action`);
    expect(log.map((l) => l.action).sort()).toEqual(['pin', 'settings', 'unpin']);
    expect(await as(db, ID.custA, `select * from ranking_log`)).toEqual([]);
  });
  it('shows the master a preview with pinned vendors first', async () => {
    await errorOf(db, ID.master, `select public.set_vendor_pin('${ID.vendorA2}', true)`);
    const rows = await as<{ vendor_id: string; pinned: boolean }>(db, ID.master, 'select * from public.ranking_preview()');
    expect(rows[0]).toMatchObject({ vendor_id: ID.vendorA2, pinned: true });
    expect(await errorOf(db, ID.vendorA, 'select * from public.ranking_preview()')).toContain('only the master');
  });
});
