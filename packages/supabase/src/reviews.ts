import type { SupabaseClient } from '@supabase/supabase-js';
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
