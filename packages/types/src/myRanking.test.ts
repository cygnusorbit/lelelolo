import { describe, expect, it } from 'vitest';
import { MyRankingRowSchema, roundPoints } from './index';

const ranked = { ranked: true, score: 50, place: 2, of: 4, top_rated: false, pinned: false, sponsored: true, stars: 4, review_count: 0, reply_rate: 0, done: 0, cancelled: 0, completed_cap: 50,
  points: { stars: 40, replies: 0, finished_jobs: 0, cancellations: 0, new_vendor: 10 } };

describe('my ranking', () => {
  it('reads a ranked Vendor and a shop that is not ranked yet', () => {
    expect(MyRankingRowSchema.parse(ranked)).toMatchObject({ ranked: true, place: 2, of: 4, sponsored: true });
    expect(MyRankingRowSchema.parse({ ranked: false })).toEqual({ ranked: false });
  });
  it('reads numbers that arrive as text and refuses a broken answer', () => {
    expect(MyRankingRowSchema.parse({ ...ranked, score: '63.5', points: { ...ranked.points, stars: '40.0' } })).toMatchObject({ score: 63.5 });
    expect(MyRankingRowSchema.safeParse({ ...ranked, place: 'x' }).success).toBe(false);
    expect(MyRankingRowSchema.safeParse({ ranked: true }).success).toBe(false);
  });
  it('rounds points to one decimal', () => {
    expect(roundPoints(12.34)).toBe(12.3);
    expect(roundPoints(-6.66)).toBe(-6.7);
  });
});
