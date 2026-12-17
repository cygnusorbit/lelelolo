import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const mine = async (who: string) => (await as<{ m: Record<string, unknown> & { tier: { name_en: string }; next_tier: { name_en: string } | null } }>(db, who, 'select public.my_member() as m'))[0]!.m;
const rate = async (customer: string, rating: number) => {
  const o = (await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status, proof_photo_count) values ('${ID.fA}','${customer}','${ID.vendorA}',1000,'done',1) returning id`)).rows[0]!.id;
  await su(`insert into customer_ratings (franchise_id, order_id, vendor_id, customer_id, rating) values ('${ID.fA}','${o}','${ID.vendorA}','${customer}',${rating})`);
};

beforeEach(async () => { db = await makeDb(); });

describe('member tiers and star rank', () => {
  it('starts at Member and names the next tier', async () => {
    const m = await mine(ID.custA);
    expect(m.tier.name_en).toBe('Member');
    expect(m.next_tier?.name_en).toBe('Silver');
  });
  it('the master edits tiers; nobody else can', async () => {
    expect(await errorOf(db, ID.custA, `update member_tiers set name_en = 'X' where from_level = 5`)).toBeNull(); // RLS hides the row: nothing changes
    expect((await as<{ name_en: string }>(db, ID.custA, `select name_en from member_tiers where from_level = 5`))[0]!.name_en).toBe('Silver');
    await as(db, ID.master, `update member_tiers set name_en = 'Bronze' where from_level = 5`);
    expect((await mine(ID.custA)).next_tier?.name_en).toBe('Bronze');
    expect(await errorOf(db, ID.custA, `select public.set_member_settings(false, 5)`)).toContain('only the master');
  });
  it('shows the Star rank only with enough ratings, only as an average, and not when switched off', async () => {
    for (let i = 0; i < 4; i++) await rate(ID.custA, 5);
    expect((await mine(ID.custA)).star_rank).toBeNull();
    await rate(ID.custA, 4);
    const m = await mine(ID.custA);
    expect(m.star_rank).toBe(4.8);
    expect(m.star_count).toBe(5);
    expect((await mine(ID.custB)).star_rank).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_member_settings(false, 5)`)).toBeNull();
    expect((await mine(ID.custA)).star_rank).toBeNull();
  });
});
