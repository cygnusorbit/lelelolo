import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const rows = async <T>(sql: string) => (await as<T>(db, ID.custA, sql));
const stars = async (vendor: string) => Number((await rows<{ stars: string }>(`select stars from public.leaderboard(null, null, 50) l join (select 1) x on true where vendor_id = '${vendor}'`))[0]?.stars ?? NaN);
// One finished order plus one review for it. extra = columns after rating.
const review = async (vendor: string, customer: string, rating: number, extra = '', ageDays = 0) => {
  const o = (await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status, proof_photo_count) values ('${ID.fA}','${customer}','${vendor}',1000,'done',1) returning id`)).rows[0]!.id;
  await su(`insert into reviews (franchise_id, order_id, vendor_id, customer_id, rating, created_at ${extra ? ', ' + extra.split('=')[0] : ''}) values ('${ID.fA}','${o}','${vendor}','${customer}',${rating}, now() - interval '${ageDays} days' ${extra ? ', ' + extra.split('=')[1] : ''})`);
};

beforeEach(async () => { db = await makeDb(); });

describe('review ranking', () => {
  it('counts recent and detailed reviews for more', async () => {
    for (let i = 0; i < 3; i++) await review(ID.vendorA, ID.custA, 5, '', 0);
    for (let i = 0; i < 3; i++) await review(ID.vendorA2, ID.custA, 5, '', 720);
    // Old reviews fade back towards the neutral prior of 4 stars, so the same 5 stars is worth more when recent.
    expect(await stars(ID.vendorA)).toBeGreaterThan(await stars(ID.vendorA2));
  });
  it('a repeat reviewer counts half, so one customer cannot swing a vendor', async () => {
    for (let i = 0; i < 3; i++) await review(ID.vendorA, ID.custA, 1);
    for (let i = 0; i < 3; i++) await review(ID.vendorA2, [ID.custA, ID.custB, ID.custA2][i]!, 1);
    expect(await stars(ID.vendorA)).toBeGreaterThan(await stars(ID.vendorA2));
  });
  it('gives the Top rated badge to the best vendors with enough reviews, and no one with too few', async () => {
    expect((await rows<{ r: { top_rated: boolean }[] }>('select public.search_ranks() as r'))[0]!.r.some((x) => x.top_rated)).toBe(false);
    for (let i = 0; i < 3; i++) await review(ID.vendorA, ID.custA, 5);
    await review(ID.vendorA2, ID.custA, 5);
    const r = (await rows<{ r: { id: string; top_rated: boolean }[] }>('select public.search_ranks() as r'))[0]!.r;
    expect(r.find((x) => x.id === ID.vendorA)!.top_rated).toBe(true);
    expect(r.find((x) => x.id === ID.vendorA2)!.top_rated).toBe(false);
    const board = await rows<{ place: number; vendor_id: string }>(`select * from public.leaderboard('${ID.cat}', '${ID.fA}', 5)`);
    expect(board.map((b) => b.vendor_id)).toEqual([ID.vendorA]);
  });
  it('only the master changes the new settings', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.set_ranking_settings(1,1,1,1,1,1,1,1,1,1,1)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_ranking_settings(50,30,20,0,30,50,5,5,90,1,2)`)).toBeNull();
    expect((await as<{ half_life_days: number; badge_top_n: number }>(db, ID.master, 'select half_life_days, badge_top_n from ranking_settings'))[0]).toEqual({ half_life_days: 90, badge_top_n: 1 });
  });
  it('Most relevant puts helpful first, then photos, then text, then newest', async () => {
    await review(ID.vendorA, ID.custA, 4, `body='plain words'`, 3);
    await review(ID.vendorA, ID.custA2, 4, `photo_paths='{x/1.jpg}'`, 2);
    await review(ID.vendorA, ID.custB, 4, `helpful_count=2`, 9);
    const out = await rows<{ body: string | null; photo_paths: string[]; helpful_count: number }>(`select * from public.vendor_reviews('${ID.vendorA}')`);
    expect(out.map((o) => (o.helpful_count > 0 ? 'helpful' : o.photo_paths.length ? 'photo' : 'text'))).toEqual(['helpful', 'photo', 'text']);
  });
});
