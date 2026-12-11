"""Phase 8c: shared review types, the Supabase reviews client, data hooks, and real ratings in discovery.
Follows: packages/supabase api factories (orders.ts, photos.ts), result.ts error mapping, hooks.ts, i18n rules (every sentence is a catalog key),
packages/discovery/rows.ts. Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_53_reviews-types-client.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_53_reviews-types-client")

TYPES = r'''import { z } from 'zod';
import { labelMap, messageText, translate } from '@lelelolo/i18n';
import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';

// Limits match the database checks in 0012_reviews.sql.
export const MAX_REVIEW_BODY = 2000;
export const MAX_REVIEW_TAGS = 5;
export const MAX_REVIEW_PHOTOS = 4;
export const MAX_REVIEW_REPLY = 1000;
export const MAX_CUSTOMER_NOTE = 500;

/** The starter topic codes (the database list is the truth: admin can add or switch off). Each has a translated label tag.<code>. */
export const REVIEW_TAGS = ['on_time', 'polite', 'clean_work', 'fair_price', 'good_communication', 'went_above'] as const;

/** Translated label for a topic code; a code with no translation (added by admin later) shows as plain words. */
export const reviewTagLabel = (code: string): string => {
  const key = `tag.${code}`;
  const text = messageText(key, 'err.generic');
  return text === key ? code.replace(/_/g, ' ') : text;
};

export const reviewSorts = ['relevant', 'newest', 'highest', 'lowest'] as const;
export type ReviewSort = (typeof reviewSorts)[number];
export const reviewSortLabel = labelMap({ relevant: 'review.sort.relevant', newest: 'review.sort.newest', highest: 'review.sort.highest', lowest: 'review.sort.lowest' });

export const reviewReasons = ['spam', 'offensive', 'fake', 'personal_info', 'other'] as const;
export type ReviewReason = (typeof reviewReasons)[number];
export const reviewReasonLabel = labelMap({ spam: 'review.reason.spam', offensive: 'review.reason.offensive', fake: 'review.reason.fake', personal_info: 'review.reason.personal_info', other: 'review.reason.other' });

// ----- Rows as the database returns them (public list function and the reviews table share one shape) -----
export const ReviewRowSchema = z.object({
  id: z.string().uuid(),
  rating: z.number().int().min(1).max(5),
  body: z.string().nullable(),
  tags: z.array(z.string()),
  photo_paths: z.array(z.string()),
  helpful_count: z.number().int(),
  vendor_reply: z.string().nullable(),
  vendor_replied_at: z.string().nullable(),
  created_at: z.string(),
  status: z.enum(['published', 'hidden']).optional(),
  reviewer_name: z.string().nullable().optional(),
  reviewer_review_count: z.number().int().optional(),
  voted_by_me: z.boolean().optional(),
});

export type ReviewView = {
  id: string;
  rating: number;
  body: string;
  tags: readonly string[];
  photoPaths: readonly string[];
  helpfulCount: number;
  vendorReply: string | null;
  vendorRepliedAtMs: number | null;
  createdAtMs: number;
  /** First name only (the server never sends a full name). */
  reviewerName: string;
  reviewerReviewCount: number;
  votedByMe: boolean;
  hidden: boolean;
};

export const toReviewView = (row: z.infer<typeof ReviewRowSchema>): ReviewView => ({
  id: row.id,
  rating: row.rating,
  body: row.body ?? '',
  tags: row.tags,
  photoPaths: row.photo_paths,
  helpfulCount: row.helpful_count,
  vendorReply: row.vendor_reply,
  vendorRepliedAtMs: row.vendor_replied_at === null ? null : Date.parse(row.vendor_replied_at),
  createdAtMs: Date.parse(row.created_at),
  reviewerName: row.reviewer_name ?? translate('review.anonymous'),
  reviewerReviewCount: row.reviewer_review_count ?? 0,
  votedByMe: row.voted_by_me ?? false,
  hidden: row.status === 'hidden',
});

/** "Fri 11 Dec, 10:00" in shop time (Bangkok for now). */
export const reviewDateText = (ms: number): string => formatLocalDateTime(ms, utcOffsetMinutes(DEFAULT_TIME_ZONE, ms));

// ----- The numbers on a review profile -----
export const RatingStatsRowSchema = z.object({
  vendor_id: z.string().uuid(),
  review_count: z.number().int(),
  rating_sum: z.number().int().optional(),
  star_counts: z.array(z.number().int()).length(5),
  tag_counts: z.record(z.string(), z.number().int()),
  rating_average: z.coerce.number().nullable(),
});

export type RatingStats = { count: number; average: number | null; starCounts: readonly number[]; tagCounts: Readonly<Record<string, number>> };
export const emptyRatingStats: RatingStats = { count: 0, average: null, starCounts: [0, 0, 0, 0, 0], tagCounts: {} };

export const toRatingStats = (row: z.infer<typeof RatingStatsRowSchema> | null): RatingStats =>
  row === null ? emptyRatingStats : { count: row.review_count, average: row.rating_average, starCounts: row.star_counts, tagCounts: row.tag_counts };

/** One bar per star, 5 stars first. share is 0 to 1 of all reviews. */
export const ratingBarShares = (stats: RatingStats): { stars: number; count: number; share: number }[] =>
  [5, 4, 3, 2, 1].map((stars) => {
    const count = stats.starCounts[stars - 1] ?? 0;
    return { stars, count, share: stats.count > 0 ? count / stats.count : 0 };
  });

/** The most mentioned topics, most first (ties by code so the order never jumps around). */
export const topTags = (stats: RatingStats, limit = 6): { code: string; count: number }[] =>
  Object.entries(stats.tagCounts)
    .filter(([, count]) => count > 0)
    .map(([code, count]) => ({ code, count }))
    .sort((a, b) => b.count - a.count || a.code.localeCompare(b.code))
    .slice(0, limit);

// ----- What a customer types before posting -----
export type ReviewDraft = { rating: number; body: string; tags: readonly string[]; photoUris: readonly string[] };
export const emptyReviewDraft: ReviewDraft = { rating: 0, body: '', tags: [], photoUris: [] };

/** Plain-words problem with the draft, or null when it can be sent. The server checks the same rules again. */
export const reviewDraftError = (d: ReviewDraft): string | null => {
  if (!Number.isInteger(d.rating) || d.rating < 1 || d.rating > 5) return translate('review.err.rating');
  if (d.body.length > MAX_REVIEW_BODY) return translate('review.err.body', { n: MAX_REVIEW_BODY });
  if (d.tags.length > MAX_REVIEW_TAGS || new Set(d.tags).size !== d.tags.length) return translate('review.err.tags', { n: MAX_REVIEW_TAGS });
  if (d.photoUris.length > MAX_REVIEW_PHOTOS) return translate('review.err.photos', { n: MAX_REVIEW_PHOTOS });
  return null;
};

/** Adds the topic, or removes it when it is already chosen. Adding past the limit is ignored. */
export const toggleReviewTag = (tags: readonly string[], code: string): string[] =>
  tags.includes(code) ? tags.filter((t) => t !== code) : tags.length >= MAX_REVIEW_TAGS ? [...tags] : [...tags, code];
'''

TYPES_TEST = r'''import { afterEach, describe, expect, it } from 'vitest';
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
'''

CLIENT = r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { translate } from '@lelelolo/i18n';
import { z } from 'zod';
import {
  RatingStatsRowSchema, REVIEW_TAGS, ReviewRowSchema, reviewDraftError, toRatingStats, toReviewView,
  MAX_CUSTOMER_NOTE, type RatingStats, type ReviewDraft, type ReviewReason, type ReviewSort, type ReviewView,
} from '@lelelolo/types';
import { MAX_PHOTO_BYTES, readWithFetch, type ReadFile } from './photos';
import { failed, ok, unexpected, type ApiResult } from './result';

export const REVIEW_PHOTO_BUCKET = 'review-photos';
export const REVIEW_PAGE_SIZE = 20;
const REVIEW_COLUMNS = 'id, rating, body, tags, photo_paths, helpful_count, vendor_reply, vendor_replied_at, created_at, status';

export type ReviewQuery = { sort: ReviewSort; stars: number | null; withPhotos: boolean; tag: string | null; offset: number };
export const defaultReviewQuery: ReviewQuery = { sort: 'relevant', stars: null, withPhotos: false, tag: null, offset: 0 };
export type ReviewItem = ReviewView & { photoUrls: string[] };

const fileName = (): string => `${Date.now()}-${Math.random().toString(36).slice(2, 10)}.jpg`;

/** Reviews and ratings. Review photos are public (they are shown on the shop page); each customer writes only into their own folder. */
export const createReviewsApi = (client: SupabaseClient, readFile: ReadFile = readWithFetch) => {
  const publicUrl = (path: string): string => client.storage.from(REVIEW_PHOTO_BUCKET).getPublicUrl(path).data.publicUrl;

  const toItems = (rows: unknown): ApiResult<ReviewItem[]> => {
    const parsed = z.array(ReviewRowSchema).safeParse(rows);
    if (!parsed.success) return unexpected();
    return ok(parsed.data.map((row) => {
      const view = toReviewView(row);
      return { ...view, photoUrls: view.photoPaths.map(publicUrl) };
    }));
  };

  const uploadPhoto = async (userId: string, uri: string): Promise<ApiResult<string>> => {
    let bytes: ArrayBuffer;
    try { bytes = await readFile(uri); } catch { return { ok: false, message: translate('photo.readFailedTake') }; }
    if (bytes.byteLength === 0) return { ok: false, message: translate('photo.empty') };
    if (bytes.byteLength > MAX_PHOTO_BYTES) return { ok: false, message: translate('photo.tooLarge') };
    const path = `${userId}/${fileName()}`;
    const r = await client.storage.from(REVIEW_PHOTO_BUCKET).upload(path, bytes, { contentType: 'image/jpeg' });
    if (r.error) return { ok: false, message: translate('photo.uploadFailed') };
    return ok(path);
  };

  const removePhotos = (paths: readonly string[]): void => {
    if (paths.length > 0) void client.storage.from(REVIEW_PHOTO_BUCKET).remove([...paths]); // do not leave unrecorded files behind
  };

  return {
    /** One page of a shop's public reviews (published only). */
    async listReviews(vendorId: string, q: ReviewQuery): Promise<ApiResult<ReviewItem[]>> {
      const { data, error } = await client.rpc('vendor_reviews', { p_vendor: vendorId, p_sort: q.sort, p_stars: q.stars, p_with_photos: q.withPhotos, p_tag: q.tag, p_limit: REVIEW_PAGE_SIZE, p_offset: q.offset });
      if (error) return failed(error);
      return toItems(data);
    },

    /** The shop's own published reviews, newest first (for the provider app; the database lets a shop read only its own). */
    async listForShop(limit = 50): Promise<ApiResult<ReviewItem[]>> {
      const { data, error } = await client.from('reviews').select(REVIEW_COLUMNS).eq('status', 'published').order('created_at', { ascending: false }).limit(limit);
      if (error) return failed(error);
      return toItems(data);
    },

    async stats(vendorId: string): Promise<ApiResult<RatingStats>> {
      const { data, error } = await client.from('vendor_rating_stats').select('vendor_id, review_count, rating_sum, star_counts, tag_counts, rating_average').eq('vendor_id', vendorId).maybeSingle();
      if (error) return failed(error);
      if (data === null) return ok(toRatingStats(null));
      const parsed = RatingStatsRowSchema.safeParse(data);
      return parsed.success ? ok(toRatingStats(parsed.data)) : unexpected();
    },

    /** Topic codes a customer can pick. Falls back to the starter list if the list cannot be loaded. */
    async tagCodes(): Promise<string[]> {
      const { data, error } = await client.from('review_tag_codes').select('code').eq('active', true).order('code');
      const parsed = z.array(z.object({ code: z.string() })).safeParse(data);
      return error || !parsed.success || parsed.data.length === 0 ? [...REVIEW_TAGS] : parsed.data.map((r) => r.code);
    },

    /** The review I wrote for this order, or null. */
    async myReview(orderId: string): Promise<ApiResult<ReviewItem | null>> {
      const { data, error } = await client.from('reviews').select(REVIEW_COLUMNS).eq('order_id', orderId).maybeSingle();
      if (error) return failed(error);
      if (data === null) return ok(null);
      const items = toItems([data]);
      return items.ok ? ok(items.data[0] ?? null) : items;
    },

    /** Posts the review. Photos go into my own folder first and are removed again if the server refuses the review. */
    async submit(userId: string, orderId: string, draft: ReviewDraft): Promise<ApiResult<string>> {
      const problem = reviewDraftError(draft);
      if (problem) return { ok: false, message: problem };
      const paths: string[] = [];
      for (const uri of draft.photoUris) {
        const up = await uploadPhoto(userId, uri);
        if (!up.ok) { removePhotos(paths); return up; }
        paths.push(up.data);
      }
      const body = draft.body.trim();
      const { data, error } = await client.rpc('submit_review', { p_order: orderId, p_rating: draft.rating, p_body: body === '' ? null : body, p_tags: [...draft.tags], p_photo_paths: paths });
      if (error) { removePhotos(paths); return failed(error); }
      const id = z.string().uuid().safeParse(data);
      return id.success ? ok(id.data) : unexpected();
    },

    /** The shop answers a review in public. */
    async reply(reviewId: string, text: string): Promise<ApiResult<null>> {
      const { error } = await client.rpc('reply_to_review', { p_review: reviewId, p_text: text });
      return error ? failed(error) : ok(null);
    },

    /** Marks or unmarks a review as helpful; returns the new count. */
    async setHelpful(reviewId: string, on: boolean): Promise<ApiResult<number>> {
      const { data, error } = await client.rpc('set_review_helpful', { p_review: reviewId, p_on: on });
      if (error) return failed(error);
      const n = z.number().int().safeParse(data);
      return n.success ? ok(n.data) : unexpected();
    },

    async report(reviewId: string, reason: ReviewReason, note: string): Promise<ApiResult<null>> {
      const trimmed = note.trim();
      const { error } = await client.rpc('report_review', { p_review: reviewId, p_reason: reason, p_note: trimmed === '' ? null : trimmed });
      return error ? failed(error) : ok(null);
    },

    /** The shop rates a customer after a finished job. Private: only the shop and the admins can read it. */
    async rateCustomer(orderId: string, rating: number, note: string): Promise<ApiResult<null>> {
      if (!Number.isInteger(rating) || rating < 1 || rating > 5) return { ok: false, message: translate('review.err.rating') };
      if (note.length > MAX_CUSTOMER_NOTE) return { ok: false, message: translate('review.err.note', { n: MAX_CUSTOMER_NOTE }) };
      const trimmed = note.trim();
      const { error } = await client.rpc('rate_customer', { p_order: orderId, p_rating: rating, p_note: trimmed === '' ? null : trimmed });
      return error ? failed(error) : ok(null);
    },

    /** Has this shop already rated the customer of this order? */
    async customerRated(orderId: string): Promise<ApiResult<boolean>> {
      const { data, error } = await client.from('customer_ratings').select('id').eq('order_id', orderId).maybeSingle();
      if (error) return failed(error);
      return ok(data !== null);
    },
  };
};

export type ReviewsApi = ReturnType<typeof createReviewsApi>;
'''

CLIENT_TEST = r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createReviewsApi, defaultReviewQuery, REVIEW_PAGE_SIZE } from './reviews';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const USER = '123e4567-e89b-12d3-a456-426614174002';
type Res = { data?: unknown; error?: { message: string } | null };

const fake = (res: Res, storage: Record<string, unknown> = {}) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop === 'then') return (r: (v: unknown) => void) => r(done);
      return (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); };
    },
  };
  const base = new Proxy(chain, handler) as unknown as Record<string, unknown>;
  const rpc = (name: string, args: unknown) => { spy('rpc', name, args); return Promise.resolve(done); };
  const client = { ...base, from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc, storage: { from: () => storage } } as unknown as SupabaseClient;
  return { client, spy };
};

const bucket = () => ({
  upload: vi.fn().mockResolvedValue({ error: null }),
  remove: vi.fn().mockResolvedValue({ error: null }),
  getPublicUrl: (p: string) => ({ data: { publicUrl: `https://cdn.test/${p}` } }),
});
const file = async () => new ArrayBuffer(10);
const draft = { rating: 5, body: '  Great  ', tags: ['polite'], photoUris: ['file://a.jpg'] };

describe('reviews api: posting', () => {
  it('rejects a bad draft before calling the server', async () => {
    const { client, spy } = fake({ data: ID });
    const r = await createReviewsApi(client, file).submit(USER, ID, { ...draft, rating: 0 });
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
  it('uploads photos into my own folder, then sends their paths with the trimmed text', async () => {
    const st = bucket();
    const { client, spy } = fake({ data: ID }, st);
    const r = await createReviewsApi(client, file).submit(USER, ID, draft);
    expect(r).toEqual({ ok: true, data: ID });
    const path = st.upload.mock.calls[0]?.[0] as string;
    expect(path.startsWith(`${USER}/`)).toBe(true);
    expect(spy).toHaveBeenCalledWith('rpc', 'submit_review', { p_order: ID, p_rating: 5, p_body: 'Great', p_tags: ['polite'], p_photo_paths: [path] });
  });
  it('sends no text as null', async () => {
    const { client, spy } = fake({ data: ID }, bucket());
    await createReviewsApi(client, file).submit(USER, ID, { ...draft, body: '   ', photoUris: [] });
    expect(spy).toHaveBeenCalledWith('rpc', 'submit_review', { p_order: ID, p_rating: 5, p_body: null, p_tags: ['polite'], p_photo_paths: [] });
  });
  it('removes the uploaded photos and explains when the server refuses', async () => {
    const st = bucket();
    const { client } = fake({ error: { message: 'this order already has a review' } }, st);
    const r = await createReviewsApi(client, file).submit(USER, ID, draft);
    expect(r).toEqual({ ok: false, message: 'This order already has a review' });
    expect(st.remove).toHaveBeenCalledTimes(1);
  });
  it('stops and cleans up when a photo cannot be read', async () => {
    const st = bucket();
    const { client, spy } = fake({ data: ID }, st);
    const api = createReviewsApi(client, async () => { throw new Error('gone'); });
    const r = await api.submit(USER, ID, draft);
    expect(r.ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });
});

describe('reviews api: reading', () => {
  const rows = [{ id: ID, rating: 4, body: 'Nice', tags: ['polite'], photo_paths: [`${USER}/p.jpg`], helpful_count: 2, vendor_reply: null, vendor_replied_at: null, created_at: '2026-12-11T03:00:00Z', reviewer_name: 'Mali', reviewer_review_count: 2, voted_by_me: false }];
  it('asks for one page with the chosen sort and filters, and adds public photo links', async () => {
    const { client, spy } = fake({ data: rows }, bucket());
    const r = await createReviewsApi(client).listReviews(ID, { ...defaultReviewQuery, sort: 'highest', stars: 5, withPhotos: true, tag: 'polite', offset: 20 });
    expect(spy).toHaveBeenCalledWith('rpc', 'vendor_reviews', { p_vendor: ID, p_sort: 'highest', p_stars: 5, p_with_photos: true, p_tag: 'polite', p_limit: REVIEW_PAGE_SIZE, p_offset: 20 });
    expect(r.ok && r.data[0]).toMatchObject({ reviewerName: 'Mali', photoUrls: [`https://cdn.test/${USER}/p.jpg`] });
  });
  it('reports a row it cannot read as a plain error instead of crashing', async () => {
    const { client } = fake({ data: [{ id: 'not-a-uuid' }] }, bucket());
    const r = await createReviewsApi(client).listReviews(ID, defaultReviewQuery);
    expect(r.ok).toBe(false);
  });
  it('gives empty stats when the shop has no reviews yet', async () => {
    const { client } = fake({ data: null });
    expect(await createReviewsApi(client).stats(ID)).toMatchObject({ ok: true, data: { count: 0, average: null } });
  });
  it('reads stats from the table', async () => {
    const { client } = fake({ data: { vendor_id: ID, review_count: 3, rating_sum: 13, star_counts: [0, 0, 0, 2, 1], tag_counts: { polite: 2 }, rating_average: 4.33 } });
    expect(await createReviewsApi(client).stats(ID)).toMatchObject({ ok: true, data: { count: 3, average: 4.33 } });
  });
  it('falls back to the starter topics when the list cannot load', async () => {
    const { client } = fake({ error: { message: 'boom' } });
    expect(await createReviewsApi(client).tagCodes()).toContain('on_time');
  });
  it('knows whether the shop already rated the customer', async () => {
    expect(await createReviewsApi(fake({ data: { id: ID } }).client).customerRated(ID)).toEqual({ ok: true, data: true });
    expect(await createReviewsApi(fake({ data: null }).client).customerRated(ID)).toEqual({ ok: true, data: false });
  });
});

describe('reviews api: other actions', () => {
  it('returns the new helpful count', async () => {
    const { client, spy } = fake({ data: 3 });
    expect(await createReviewsApi(client).setHelpful(ID, true)).toEqual({ ok: true, data: 3 });
    expect(spy).toHaveBeenCalledWith('rpc', 'set_review_helpful', { p_review: ID, p_on: true });
  });
  it('maps a refused vote to a sentence', async () => {
    const { client } = fake({ error: { message: 'you cannot vote on your own review' } });
    const r = await createReviewsApi(client).setHelpful(ID, true);
    expect(r).toEqual({ ok: false, message: 'You cannot mark your own review as helpful' });
  });
  it('sends a reply and a report', async () => {
    const a = fake({ data: null });
    expect(await createReviewsApi(a.client).reply(ID, 'Thank you')).toEqual({ ok: true, data: null });
    expect(a.spy).toHaveBeenCalledWith('rpc', 'reply_to_review', { p_review: ID, p_text: 'Thank you' });
    const b = fake({ data: null });
    await createReviewsApi(b.client).report(ID, 'spam', '  ');
    expect(b.spy).toHaveBeenCalledWith('rpc', 'report_review', { p_review: ID, p_reason: 'spam', p_note: null });
  });
  it('checks the customer rating before calling the server', async () => {
    const { client, spy } = fake({ data: null });
    const api = createReviewsApi(client);
    expect((await api.rateCustomer(ID, 9, '')).ok).toBe(false);
    expect((await api.rateCustomer(ID, 4, 'x'.repeat(501))).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    expect((await api.rateCustomer(ID, 4, ' fine ')).ok).toBe(true);
    expect(spy).toHaveBeenCalledWith('rpc', 'rate_customer', { p_order: ID, p_rating: 4, p_note: 'fine' });
  });
});
'''

DISC_TEST = r'''import { describe, expect, it } from 'vitest';
import { listingsFromRows } from './rows';
import { displayRating } from './search';

const id = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;
const row = (n: number) => ({ id: id(n), shop_name: `Shop ${n}`, category_id: id(9), lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [] });

describe('listingsFromRows with ratings', () => {
  it('carries each shop rating and review count', () => {
    const [a, b] = listingsFromRows([row(1), row(2)], [], [{ vendor_id: id(1), review_count: 5, rating_average: 4.6 }]);
    expect(a).toMatchObject({ ratingAverage: 4.6, reviewCount: 5 });
    expect(b).toMatchObject({ ratingAverage: null, reviewCount: 0 });
  });
  it('shows no star average until the shop has enough reviews', () => {
    const [few, enough] = listingsFromRows([row(1), row(2)], [], [{ vendor_id: id(1), review_count: 2, rating_average: 5 }, { vendor_id: id(2), review_count: 3, rating_average: 4.25 }]);
    expect(few && displayRating(few)).toBeNull();
    expect(enough && displayRating(enough)).toBe(4.3);
  });
  it('ignores ratings of shops that are not listed', () => {
    expect(listingsFromRows([row(1)], [], [{ vendor_id: id(7), review_count: 9, rating_average: 5 }])[0]?.reviewCount).toBe(0);
  });
});
'''

p.create("packages/types/src/reviews.ts", TYPES)
p.create("packages/types/src/reviews.test.ts", TYPES_TEST)
p.create("packages/supabase/src/reviews.ts", CLIENT)
p.create("packages/supabase/src/reviews.test.ts", CLIENT_TEST)
p.create("packages/discovery/src/rows.ratings.test.ts", DISC_TEST)

p.replace_once("packages/types/src/index.ts", "export * from './money';\n", "export * from './money';\nexport * from './reviews';\n")

# --- error mapping ---
p.replace_once("packages/types/src/orderView.ts", "[/offer not found|request not found/i, 'err.notFound'],", "[/offer not found|request not found|order not found/i, 'err.notFound'],")
p.replace_once("packages/types/src/orderView.ts", "    [/^not allowed$/i, 'err.noAccess'],\n  ];", """    [/you can review an order after it is done/i, 'err.reviewNotDone'],
    [/already has a review/i, 'err.reviewExists'],
    [/rating must be 1 to 5/i, 'err.reviewRating'],
    [/the review is too long/i, 'err.reviewTooLong'],
    [/use at most 5 tags|tags must not repeat|unknown tag/i, 'err.reviewTags'],
    [/at most 4 photos|photos must be in your own folder/i, 'err.reviewPhotos'],
    [/the reply is empty|the reply is too long/i, 'err.replyBad'],
    [/review not found/i, 'err.reviewGone'],
    [/cannot vote on your own review/i, 'err.ownVote'],
    [/you cannot report your own review/i, 'err.ownReport'],
    [/unknown reason|the note is too long/i, 'err.reportBad'],
    [/you can rate a customer after the order is done/i, 'err.rateCustomerNotDone'],
    [/you already rated this customer/i, 'err.alreadyRated'],
    [/^not allowed$/i, 'err.noAccess'],
  ];""")

# --- hooks ---
H = "packages/supabase/src/hooks.ts"
p.replace_once(H, "import { createTrackingApi, type LiveLocation, type TrackingApi } from './tracking';",
  "import { createTrackingApi, type LiveLocation, type TrackingApi } from './tracking';\nimport { createReviewsApi, REVIEW_PAGE_SIZE, type ReviewItem, type ReviewQuery, type ReviewsApi } from './reviews';")
p.replace_once(H, "import { seedCategories, type CategoryInfo,", "import { emptyRatingStats, seedCategories, type CategoryInfo, type RatingStats,")
p.replace_once(H, "photos: PhotosApi; tracking: TrackingApi };", "photos: PhotosApi; tracking: TrackingApi; reviews: ReviewsApi };")
p.replace_once(H, "tracking: createTrackingApi(client) } : null), [client]);", "tracking: createTrackingApi(client), reviews: createReviewsApi(client) } : null), [client]);")
p.replace_once(H, "  /** All orders I can see, refreshed live. */", r'''  /** A shop's public reviews with its numbers. Changing sort or filters starts again from the first page; late answers from an older choice are ignored. */
  const useVendorReviews = (vendorId: string | null, query: Omit<ReviewQuery, 'offset'>) => {
    const apis = useApis();
    const { sort, stars, withPhotos, tag } = query;
    const [items, setItems] = useState<ReviewItem[]>([]);
    const [stats, setStats] = useState<RatingStats>(emptyRatingStats);
    const [loading, setLoading] = useState(true);
    const [hasMore, setHasMore] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const latest = useRef(0);
    const fetchPage = useCallback(async (offset: number) => {
      if (!apis || !vendorId) { setLoading(false); return; }
      const mine = ++latest.current;
      const r = await apis.reviews.listReviews(vendorId, { sort, stars, withPhotos, tag, offset });
      if (mine !== latest.current) return;
      setLoading(false);
      if (!r.ok) { setError(r.message); return; }
      setError(null);
      setItems((cur) => (offset === 0 ? r.data : [...cur, ...r.data]));
      setHasMore(r.data.length >= REVIEW_PAGE_SIZE);
    }, [apis, vendorId, sort, stars, withPhotos, tag]);
    useEffect(() => { setLoading(true); void fetchPage(0); }, [fetchPage]);
    useEffect(() => {
      if (!apis || !vendorId) return undefined;
      let alive = true;
      void apis.reviews.stats(vendorId).then((r) => { if (alive && r.ok) setStats(r.data); });
      return () => { alive = false; };
    }, [apis, vendorId]);
    const loadMore = useCallback(() => fetchPage(items.length), [fetchPage, items.length]);
    const reload = useCallback(() => fetchPage(0), [fetchPage]);
    const setVote = useCallback((id: string, voted: boolean, count: number) => setItems((cur) => cur.map((i) => (i.id === id ? { ...i, votedByMe: voted, helpfulCount: count } : i))), []);
    return { items, stats, loading, error, hasMore, loadMore, reload, setVote };
  };

  /** The provider's own published reviews (newest first), for the provider app. */
  const useShopReviews = () => {
    const apis = useApis();
    const [items, setItems] = useState<ReviewItem[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.reviews.listForShop();
      if (r.ok) { setItems(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => { void reload(); }, [reload]);
    return { items, error, reload };
  };

  /** All orders I can see, refreshed live. */''')
p.replace_once(H, "  return { useApis, useOrders,", "  return { useApis, useVendorReviews, useShopReviews, useOrders,")

# --- exports ---
p.replace_once("packages/supabase/src/index.ts", "export * from './tracking';\n", "export * from './tracking';\nexport * from './reviews';\n")

# --- discovery ---
R = "packages/discovery/src/rows.ts"
p.replace_once(R, "export const CategoryRowSchema =", "export const RatingRowSchema = z.object({ vendor_id: z.string().uuid(), review_count: z.number().int(), rating_average: z.coerce.number().nullable() });\nexport const CategoryRowSchema =")
p.replace_once(R, " * Ratings and the verified badge arrive with the reviews and verification phases; until then they are empty.\n */\nexport const listingsFromRows = (vendors: readonly z.infer<typeof VendorRowSchema>[], offers: readonly z.infer<typeof OfferPriceRowSchema>[]): VendorListing[] => {",
  " * Ratings come from vendor_rating_stats (a shop with no row has none). The verified badge arrives with the verification phase.\n */\nexport const listingsFromRows = (\n  vendors: readonly z.infer<typeof VendorRowSchema>[],\n  offers: readonly z.infer<typeof OfferPriceRowSchema>[],\n  ratings: readonly z.infer<typeof RatingRowSchema>[] = [],\n): VendorListing[] => {\n  const rating = new Map(ratings.map((r) => [r.vendor_id, r] as const));")
p.replace_once(R, "      ratingAverage: null, reviewCount: 0, minPriceMinor", "      ratingAverage: rating.get(v.id)?.rating_average ?? null, reviewCount: rating.get(v.id)?.review_count ?? 0, minPriceMinor")
C = "apps/customer/src/data/useCatalog.ts"
p.replace_once(C, "import { CategoryRowSchema, OfferPriceRowSchema, VendorRowSchema,", "import { CategoryRowSchema, OfferPriceRowSchema, RatingRowSchema, VendorRowSchema,")
p.replace_once(C, "const [v, o, c] = await Promise.all([", "const [v, o, c, r] = await Promise.all([")
p.replace_once(C, "        client.from('categories').select('id, name').order('name'),\n      ]);", "        client.from('categories').select('id, name').order('name'),\n        client.from('vendor_rating_stats').select('vendor_id, review_count, rating_average'),\n      ]);")
p.replace_once(C, "      const cats = z.array(CategoryRowSchema).safeParse(c.data);\n", "      const cats = z.array(CategoryRowSchema).safeParse(c.data);\n      // Ratings are a bonus: if they cannot load, the shops still show (without stars) instead of an empty map.\n      const ratingRows = z.array(RatingRowSchema).safeParse(r.data);\n")
p.replace_once(C, "listingsFromRows(vendors.data, offers.data)", "listingsFromRows(vendors.data, offers.data, !r.error && ratingRows.success ? ratingRows.data : [])")

# --- i18n ---
add = p.add
for code, en, th in [
    ('on_time', 'On time', 'ตรงเวลา'), ('polite', 'Polite', 'สุภาพ'), ('clean_work', 'Clean work', 'งานเรียบร้อย สะอาด'),
    ('fair_price', 'Fair price', 'ราคาเป็นธรรม'), ('good_communication', 'Good communication', 'สื่อสารดี'), ('went_above', 'Went the extra mile', 'ใส่ใจเกินคาด')]:
    add(f'tag.{code}', en, th)
for k, en, th in [
    ('relevant', 'Most relevant', 'เกี่ยวข้องที่สุด'), ('newest', 'Newest', 'ใหม่ที่สุด'), ('highest', 'Highest rating', 'คะแนนสูงสุด'), ('lowest', 'Lowest rating', 'คะแนนต่ำสุด')]:
    add(f'review.sort.{k}', en, th)
for k, en, th in [
    ('spam', 'Spam', 'สแปม'), ('offensive', 'Offensive', 'ไม่สุภาพ'), ('fake', 'Fake review', 'รีวิวปลอม'),
    ('personal_info', 'Shows personal details', 'เปิดเผยข้อมูลส่วนตัว'), ('other', 'Something else', 'อื่น ๆ')]:
    add(f'review.reason.{k}', en, th)
add('review.anonymous', 'Customer', 'ลูกค้า')
add('review.err.rating', 'Choose 1 to 5 stars', 'เลือก 1 ถึง 5 ดาว')
add('review.err.body', 'The review can be up to {{n}} characters', 'รีวิวยาวได้ไม่เกิน {{n}} ตัวอักษร')
add('review.err.tags', 'Choose up to {{n}} different topics', 'เลือกหัวข้อที่ไม่ซ้ำกันได้สูงสุด {{n}} หัวข้อ')
add('review.err.photos', 'Add up to {{n}} photos', 'เพิ่มรูปได้สูงสุด {{n}} รูป')
add('review.err.note', 'The note can be up to {{n}} characters', 'บันทึกยาวได้ไม่เกิน {{n}} ตัวอักษร')
for k, en, th in [
    ('reviewNotDone', 'You can review an order after it is done', 'รีวิวได้หลังจากงานเสร็จแล้ว'),
    ('reviewExists', 'This order already has a review', 'คำสั่งซื้อนี้มีรีวิวแล้ว'),
    ('reviewRating', 'Choose 1 to 5 stars', 'เลือก 1 ถึง 5 ดาว'),
    ('reviewTooLong', 'The review is too long', 'รีวิวยาวเกินไป'),
    ('reviewTags', 'Please check the topics you chose', 'กรุณาตรวจสอบหัวข้อที่เลือก'),
    ('reviewPhotos', 'Please check the photos', 'กรุณาตรวจสอบรูปภาพ'),
    ('replyBad', 'The reply is empty or too long', 'คำตอบว่างเปล่าหรือยาวเกินไป'),
    ('reviewGone', 'That review is no longer there', 'ไม่พบรีวิวนี้แล้ว'),
    ('ownVote', 'You cannot mark your own review as helpful', 'ไม่สามารถกดเป็นประโยชน์กับรีวิวของตัวเอง'),
    ('ownReport', 'You cannot report your own review', 'ไม่สามารถรายงานรีวิวของตัวเอง'),
    ('reportBad', 'Please check the report and try again', 'กรุณาตรวจสอบรายงานแล้วลองอีกครั้ง'),
    ('rateCustomerNotDone', 'You can rate a customer after the order is done', 'ให้คะแนนลูกค้าได้หลังงานเสร็จแล้ว'),
    ('alreadyRated', 'You already rated this customer', 'คุณให้คะแนนลูกค้าคนนี้แล้ว')]:
    add(f'err.{k}', en, th)

p.finish()
print("\n".join(p.notes) if p.notes else "ok")
