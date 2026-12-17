import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const pinnedFor = async (who: string, vendor: string) => (await as<{ r: { id: string; pinned: boolean }[] }>(db, who, 'select public.search_ranks() as r'))[0]!.r.find((x) => x.id === vendor)?.pinned;
beforeEach(async () => { db = await makeDb(); });

describe('franchise pins', () => {
  it('staff pin their own territory vendors; only customers of that territory see the pin', async () => {
    expect(await pinnedFor(ID.custA, ID.vendorA)).toBe(false);
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toBeNull();
    expect(await pinnedFor(ID.custA, ID.vendorA)).toBe(true);
    expect(await pinnedFor(ID.custB, ID.vendorA)).toBe(false); // another territory
    const list = await as<{ vendor_id: string; pinned: boolean }>(db, ID.staffA, 'select vendor_id, pinned from public.franchise_pin_list()');
    expect(list.find((r) => r.vendor_id === ID.vendorA)?.pinned).toBe(true);
    expect(list.some((r) => r.vendor_id === ID.vendorB)).toBe(false);
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA}', false)`)).toBeNull();
    expect(await pinnedFor(ID.custA, ID.vendorA)).toBe(false);
  });
  it('only staff of that franchise, only its vendors, and within the limit', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toContain('only franchise staff');
    expect(await errorOf(db, ID.master, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toContain('only franchise staff');
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorB}', true)`)).toContain('vendor not found');
    expect(await errorOf(db, ID.staffA, `select * from public.set_max_franchise_pins(1)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_max_franchise_pins(1)`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA}', true)`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_pin('${ID.vendorA2}', true)`)).toContain('pin limit reached');
    const log = await as<{ action: string }>(db, ID.master, `select action from ranking_log`);
    expect(log.map((l) => l.action)).toContain('pin');
  });
});
