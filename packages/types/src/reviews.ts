import { z } from 'zod';
import { labelMap, messageText, translate } from '@lelelolo/i18n';
import { formatLocalDateTime, utcOffsetMinutes } from './booking';
import { activeTimeZone } from './countrySettings';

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

/** "Fri 11 Dec, 10:00" in the given time zone, otherwise the person's territory's. */
export const reviewDateText = (ms: number, timeZone: string = activeTimeZone()): string => formatLocalDateTime(ms, utcOffsetMinutes(timeZone, ms));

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
