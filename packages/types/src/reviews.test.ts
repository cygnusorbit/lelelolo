import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';
import {
  MAX_REVIEW_PHOTOS, REVIEW_TAGS, emptyRatingStats, friendlyOrderError, ratingBarShares, reviewDraftError, reviewSortLabel, reviewTagLabel, toRatingStats, toReviewView,
  toggleReviewTag, topTags, ReviewRowSchema, RatingStatsRowSchema,
} from './index';

const THAI = /[฀-๿]/;
afterEach(() => setActiveTranslator('en', createTranslator('en')));
const ID = '123e4567-e89b-12d3-a456-426614174001';
const row = (over: Record<string, unknown> = {}) => ({
  id: ID, rating: 5, body: null, tags: [], photo_paths: [], helpful_count: 0, vendor_reply: null, vendor_replied_at: null, created_at: '2026-12-11T03:00:00Z', ...over,
});

describe('review rows', () => {
  it('turns a row into a view with safe defaults', () => {
    const v = toReviewView(ReviewRowSchema.parse(row()));
    expect(v).toMatchObject({ rating: 5, body: '', reviewerName: 'Customer', reviewerReviewCount: 0, votedByMe: false, hidden: false, vendorReply: null, vendorRepliedAtMs: null });
    expect(v.createdAtMs).toBe(Date.parse('2026-12-11T03:00:00Z'));
  });
  it('keeps the reply, first name and vote', () => {
    const v = toReviewView(ReviewRowSchema.parse(row({ vendor_reply: 'Thanks!', vendor_replied_at: '2026-12-12T01:00:00Z', reviewer_name: 'Somchai', reviewer_review_count: 3, voted_by_me: true, status: 'hidden' })));
    expect(v).toMatchObject({ vendorReply: 'Thanks!', reviewerName: 'Somchai', reviewerReviewCount: 3, votedByMe: true, hidden: true });
  });
  it('rejects a rating outside 1 to 5', () => {
    expect(ReviewRowSchema.safeParse(row({ rating: 6 })).success).toBe(false);
    expect(ReviewRowSchema.safeParse(row({ rating: 0 })).success).toBe(false);
  });
});

describe('rating stats', () => {
  const stats = toRatingStats(RatingStatsRowSchema.parse({ vendor_id: ID, review_count: 4, rating_sum: 18, star_counts: [0, 0, 1, 1, 2], tag_counts: { polite: 3, on_time: 3, fair_price: 1 }, rating_average: '4.50' }));
  it('reads the average (numeric text) and counts', () => {
    expect(stats).toMatchObject({ count: 4, average: 4.5 });
    expect(toRatingStats(null)).toBe(emptyRatingStats);
  });
  it('makes bars from 5 stars down with shares of all reviews', () => {
    expect(ratingBarShares(stats).map((b) => [b.stars, b.count, b.share])).toEqual([[5, 2, 0.5], [4, 1, 0.25], [3, 1, 0.25], [2, 0, 0], [1, 0, 0]]);
    expect(ratingBarShares(emptyRatingStats).every((b) => b.share === 0)).toBe(true);
  });
  it('lists topics most mentioned first, ties by code, and honours the limit', () => {
    expect(topTags(stats).map((t) => t.code)).toEqual(['on_time', 'polite', 'fair_price']);
    expect(topTags(stats, 1)).toHaveLength(1);
  });
});

describe('review draft', () => {
  const ok = { rating: 4, body: 'Good', tags: ['polite'], photoUris: [] as string[] };
  it('accepts a good draft and a star-only draft', () => {
    expect(reviewDraftError(ok)).toBeNull();
    expect(reviewDraftError({ rating: 1, body: '', tags: [], photoUris: [] })).toBeNull();
  });
  it('explains each problem', () => {
    expect(reviewDraftError({ ...ok, rating: 0 })).toBe('Choose 1 to 5 stars');
    expect(reviewDraftError({ ...ok, body: 'x'.repeat(2001) })).toMatch(/2000/);
    expect(reviewDraftError({ ...ok, tags: ['a', 'a'] })).toMatch(/5/);
    expect(reviewDraftError({ ...ok, tags: ['a', 'b', 'c', 'd', 'e', 'f'] })).toMatch(/5/);
    expect(reviewDraftError({ ...ok, photoUris: Array.from({ length: MAX_REVIEW_PHOTOS + 1 }, (_, i) => `file://${i}`) })).toMatch(/4/);
  });
  it('toggles topics and stops at the limit', () => {
    expect(toggleReviewTag([], 'polite')).toEqual(['polite']);
    expect(toggleReviewTag(['polite'], 'polite')).toEqual([]);
    expect(toggleReviewTag(['a', 'b', 'c', 'd', 'e'], 'f')).toEqual(['a', 'b', 'c', 'd', 'e']);
  });
});

describe('review wording', () => {
  it('every starter topic has an English and a Thai label; an unknown code reads as plain words', () => {
    expect(reviewTagLabel('on_time')).toBe('On time');
    expect(reviewTagLabel('free_coffee')).toBe('free coffee');
    setActiveTranslator('th', createTranslator('th'));
    expect(REVIEW_TAGS.every((c) => THAI.test(reviewTagLabel(c)))).toBe(true);
    expect(reviewSortLabel.newest).toMatch(THAI);
  });
  it('database review errors become sentences in both languages', () => {
    const cases: [string, RegExp][] = [
      ['you can review an order after it is done', /after it is done/],
      ['this order already has a review', /already has a review/],
      ['you cannot vote on your own review', /your own review/],
      ['you cannot report your own review', /your own review/],
      ['you already rated this customer', /already rated/],
      ['order not found', /could not be found/],
    ];
    for (const [raw, re] of cases) expect(friendlyOrderError(raw)).toMatch(re);
    expect(friendlyOrderError('unknown tag')).not.toBe(friendlyOrderError('something unrelated xyz'));
    setActiveTranslator('th', createTranslator('th'));
    for (const [raw] of cases) expect(friendlyOrderError(raw)).toMatch(THAI);
  });
});
