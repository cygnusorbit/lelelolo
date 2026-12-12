import { distanceMeters, isAvailableNow, isVisibleOnMap, type GeoPoint, type ScheduleSlot } from '@lelelolo/types';

export type VendorListing = {
  id: string;
  name: string;
  categoryId: string;
  location: GeoPoint;
  online: boolean;
  published: boolean;
  approved: boolean;
  verified: boolean;
  /** Joined during the beta: shows the Founding vendor tag. */
  founding?: boolean;
  ratingAverage: number | null;
  reviewCount: number;
  minPriceMinor: number | null;
  kinds: ReadonlyArray<'service' | 'product'>;
  schedule: readonly ScheduleSlot[];
  /** The shop's profile photo (path in the public vendor-photos bucket), when it has one. */
  photoPath?: string | null;
  /** Percent (0 to 50) a Pro provider ranks higher: "nearest" counts their distance as that much shorter, and they win ties in "top rated". The radius still uses the true distance. */
  boostPercent?: number;
};

export type Bounds = { north: number; south: number; east: number; west: number };
export type SortKey = 'nearest' | 'top_rated' | 'lowest_price';

export type SearchFilters = {
  center: GeoPoint;
  radiusM: number;
  bounds?: Bounds;
  categoryIds: readonly string[]; // empty = all categories
  availableNow: boolean;
  verifiedOnly: boolean;
  minRating?: number;
  kind?: 'service' | 'product';
  priceMinMinor?: number;
  priceMaxMinor?: number;
  sort: SortKey;
  now: { weekday: number; minutes: number };
};

export type SearchResult = VendorListing & { distanceM: number };

/** Averages are shown only after a minimum number of reviews (design: Reviews). */
export const MIN_REVIEWS_FOR_AVERAGE = 3;
export const displayRating = (v: Pick<VendorListing, 'ratingAverage' | 'reviewCount'>, min = MIN_REVIEWS_FOR_AVERAGE): number | null =>
  v.ratingAverage !== null && v.reviewCount >= min ? Math.round(v.ratingAverage * 10) / 10 : null;

const inBounds = (p: GeoPoint, b: Bounds): boolean => p.lat <= b.north && p.lat >= b.south && p.lng <= b.east && p.lng >= b.west;

/** Everything except the category filter, so category counts can follow the other filters. */
const matchesNonCategory = (v: VendorListing, f: SearchFilters): SearchResult | null => {
  if (!v.approved || !isVisibleOnMap(v.online, v.published)) return null;
  const distanceM = distanceMeters(f.center, v.location);
  if (distanceM > f.radiusM) return null;
  if (f.bounds && !inBounds(v.location, f.bounds)) return null;
  if (f.availableNow && !isAvailableNow(v.online, v.schedule, f.now)) return null;
  if (f.verifiedOnly && !v.verified) return null;
  if (f.minRating !== undefined) {
    const r = displayRating(v);
    if (r === null || r < f.minRating) return null;
  }
  if (f.kind && !v.kinds.includes(f.kind)) return null;
  if (f.priceMinMinor !== undefined && (v.minPriceMinor === null || v.minPriceMinor < f.priceMinMinor)) return null;
  if (f.priceMaxMinor !== undefined && (v.minPriceMinor === null || v.minPriceMinor > f.priceMaxMinor)) return null;
  return { ...v, distanceM };
};

const rankDistance = (v: SearchResult): number => v.distanceM * (1 - Math.min(Math.max(v.boostPercent ?? 0, 0), 50) / 100);

const compare = (sort: SortKey) => (a: SearchResult, b: SearchResult): number => {
  const tie = a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
  if (sort === 'nearest') return rankDistance(a) - rankDistance(b) || a.distanceM - b.distanceM || tie;
  if (sort === 'top_rated') {
    const ra = displayRating(a) ?? -1;
    const rb = displayRating(b) ?? -1;
    return rb - ra || (b.boostPercent ?? 0) - (a.boostPercent ?? 0) || b.reviewCount - a.reviewCount || tie;
  }
  const pa = a.minPriceMinor ?? Number.POSITIVE_INFINITY;
  const pb = b.minPriceMinor ?? Number.POSITIVE_INFINITY;
  return pa - pb || tie;
};

/** Map and Grid share this one result list. */
export const searchVendors = (vendors: readonly VendorListing[], f: SearchFilters): SearchResult[] => {
  const wanted = new Set(f.categoryIds);
  return vendors
    .map((v) => matchesNonCategory(v, f))
    .filter((r): r is SearchResult => r !== null && (wanted.size === 0 || wanted.has(r.categoryId)))
    .sort(compare(f.sort));
};

/** Live "Plumbing (12)" counts: follow radius, visible area and the other filters; only online, published vendors. */
export const categoryCounts = (vendors: readonly VendorListing[], f: SearchFilters): Record<string, number> => {
  const counts: Record<string, number> = {};
  for (const v of vendors) {
    const r = matchesNonCategory(v, f);
    if (r) counts[r.categoryId] = (counts[r.categoryId] ?? 0) + 1;
  }
  return counts;
};

/** Toggle one category; "Select all" and "Clear" both mean an empty list (= no category restriction). */
export const toggleCategory = (selected: readonly string[], id: string): string[] =>
  selected.includes(id) ? selected.filter((c) => c !== id) : [...selected, id];
