import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const tune = (distance: string, board = 10) => `select public.set_ranking_tuning(${distance}, 3, 4, 0.25, 0.25, 0.5, 3, 5, ${board})`;

describe('ranking fine tuning', () => {
  it('starts with the old fixed numbers', async () => {
    const s = (await as<Record<string, string>>(db, ID.master, 'select distance_points_per_km, prior_reviews, prior_stars, text_bonus, photo_bonus, repeat_weight, reply_min_reviews, cancel_min_orders, leaderboard_size from ranking_settings'))[0]!;
    expect(Object.values(s).map(Number)).toEqual([2, 3, 4, 0.25, 0.25, 0.5, 3, 5, 10]);
  });
  it('only the master changes them, the apps get the distance weight, and it is logged', async () => {
    expect(await errorOf(db, ID.staffA, tune('4'))).toContain('only the master');
    expect(await errorOf(db, ID.master, tune('4'))).toBeNull();
    const rows = (await as<{ r: { distance_points: number }[] }>(db, ID.custA, 'select public.search_ranks() as r'))[0]!.r;
    expect(rows.length).toBeGreaterThan(0);
    expect(rows.every((x) => Number(x.distance_points) === 4)).toBe(true);
    expect(await errorOf(db, ID.master, tune('99'))).not.toBeNull(); // out of range is refused
    expect((await as<{ action: string }>(db, ID.master, `select action from ranking_log`)).map((l) => l.action)).toContain('settings');
  });
  it('a smaller smoothing lets a few reviews count for more', async () => {
    const stars = async () => Number((await as<{ stars: string }>(db, ID.master, `select stars from public.ranking_preview() where vendor_id = '${ID.vendorA}'`))[0]!.stars);
    const before = await stars();
    expect(before).toBeCloseTo(4, 1); // no reviews yet: the starting 4.0
    expect(await errorOf(db, ID.master, `select public.set_ranking_tuning(2, 3, 2, 0.25, 0.25, 0.5, 3, 5, 10)`)).toBeNull();
    expect(await stars()).toBeCloseTo(2, 1);
  });
});
