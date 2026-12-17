import { z } from 'zod';
import { ScheduleSlotSchema } from '@lelelolo/types';
import type { VendorListing } from './search';

export const VendorRowSchema = z.object({
  id: z.string().uuid(),
  shop_name: z.string(),
  category_id: z.string().uuid().nullable(),
  lat: z.number().nullable(),
  lng: z.number().nullable(),
  online: z.boolean(),
  published: z.boolean(),
  approved: z.boolean(),
  verified: z.boolean().optional(),
  founding_at: z.string().nullable().optional(),
  schedule: z.array(ScheduleSlotSchema),
  profile_photo_path: z.string().nullable().optional(),
});
export const OfferPriceRowSchema = z.object({ vendor_id: z.string().uuid(), price_minor: z.number().int(), type: z.string().optional() });
export const RatingRowSchema = z.object({ vendor_id: z.string().uuid(), review_count: z.number().int(), rating_average: z.coerce.number().nullable() });
export const RankRowSchema = z.object({ id: z.string().uuid(), score: z.coerce.number(), pinned: z.boolean(), top_rated: z.boolean().optional(), sponsored: z.boolean().optional(), distance_points: z.coerce.number().optional() });
export const CategoryRowSchema = z.object({ id: z.string().uuid(), name: z.string(), icon: z.string().nullish(), icon_path: z.string().nullish() });

/**
 * Turns database rows into the listings Look Around searches.
 * Vendors with no category or no location cannot be shown on a map, so they are left out.
 * Ratings come from vendor_rating_stats (a shop with no row has none). The verified flag is set by the verification review (migration 0027).
 * A vendor offering both services and products can be found under either; one with no offers counts as a service.
 */
export const listingsFromRows = (
  vendors: readonly z.infer<typeof VendorRowSchema>[],
  offers: readonly z.infer<typeof OfferPriceRowSchema>[],
  ratings: readonly z.infer<typeof RatingRowSchema>[] = [],
  boost: { percent: number; ids: readonly string[] } = { percent: 0, ids: [] },
  ranks: readonly z.infer<typeof RankRowSchema>[] = [],
): VendorListing[] => {
  const rank = new Map(ranks.map((r) => [r.id, r] as const));
  const boosted = new Set(boost.ids);
  const rating = new Map(ratings.map((r) => [r.vendor_id, r] as const));
  const minPrice = new Map<string, number>();
  const kinds = new Map<string, Set<'service' | 'product'>>();
  for (const o of offers) {
    if (o.type === 'service' || o.type === 'product') kinds.set(o.vendor_id, (kinds.get(o.vendor_id) ?? new Set()).add(o.type));
    const cur = minPrice.get(o.vendor_id);
    if (cur === undefined || o.price_minor < cur) minPrice.set(o.vendor_id, o.price_minor);
  }
  const out: VendorListing[] = [];
  for (const v of vendors) {
    if (v.category_id === null || v.lat === null || v.lng === null) continue;
    out.push({
      id: v.id, name: v.shop_name, categoryId: v.category_id, location: { lat: v.lat, lng: v.lng },
      online: v.online, published: v.published, approved: v.approved, verified: v.verified === true, founding: v.founding_at != null,
      ratingAverage: rating.get(v.id)?.rating_average ?? null, reviewCount: rating.get(v.id)?.review_count ?? 0, minPriceMinor: minPrice.get(v.id) ?? null, kinds: kinds.has(v.id) ? [...(kinds.get(v.id) ?? [])] : ['service'], schedule: v.schedule,
      photoPath: v.profile_photo_path ?? null, boostPercent: boosted.has(v.id) ? boost.percent : 0,
      rankScore: rank.get(v.id)?.score, pinned: rank.get(v.id)?.pinned === true, topRated: rank.get(v.id)?.top_rated === true, sponsored: rank.get(v.id)?.sponsored === true, distancePoints: rank.get(v.id)?.distance_points,
    });
  }
  return out;
};
