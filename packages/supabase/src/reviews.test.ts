import { describe, expect, it, vi } from 'vitest';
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
