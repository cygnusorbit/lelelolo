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
  schedule: z.array(ScheduleSlotSchema),
  profile_photo_path: z.string().nullable().optional(),
});
export const OfferPriceRowSchema = z.object({ vendor_id: z.string().uuid(), price_minor: z.number().int() });
export const RatingRowSchema = z.object({ vendor_id: z.string().uuid(), review_count: z.number().int(), rating_average: z.coerce.number().nullable() });
export const CategoryRowSchema = z.object({ id: z.string().uuid(), name: z.string() });

/**
 * Turns database rows into the listings Look Around searches.
 * Providers with no category or no location cannot be shown on a map, so they are left out.
 * Ratings come from vendor_rating_stats (a shop with no row has none). The verified badge arrives with the verification phase.
 */
export const listingsFromRows = (
  vendors: readonly z.infer<typeof VendorRowSchema>[],
  offers: readonly z.infer<typeof OfferPriceRowSchema>[],
  ratings: readonly z.infer<typeof RatingRowSchema>[] = [],
): VendorListing[] => {
  const rating = new Map(ratings.map((r) => [r.vendor_id, r] as const));
  const minPrice = new Map<string, number>();
  for (const o of offers) {
    const cur = minPrice.get(o.vendor_id);
    if (cur === undefined || o.price_minor < cur) minPrice.set(o.vendor_id, o.price_minor);
  }
  const out: VendorListing[] = [];
  for (const v of vendors) {
    if (v.category_id === null || v.lat === null || v.lng === null) continue;
    out.push({
      id: v.id, name: v.shop_name, categoryId: v.category_id, location: { lat: v.lat, lng: v.lng },
      online: v.online, published: v.published, approved: v.approved, verified: false,
      ratingAverage: rating.get(v.id)?.rating_average ?? null, reviewCount: rating.get(v.id)?.review_count ?? 0, minPriceMinor: minPrice.get(v.id) ?? null, kinds: ['service'], schedule: v.schedule,
      photoPath: v.profile_photo_path ?? null,
    });
  }
  return out;
};
