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
  /** The lowest price, in the shop's own currency. */
  minPriceMinor: number | null;
  currency?: string | null;
  /** The same price in the viewer's currency, for Lowest price and the price filter only. Null when it is unknown (no exchange rate). Missing means the same as minPriceMinor. */
  comparePriceMinor?: number | null;
  kinds: ReadonlyArray<'service' | 'product'>;
  schedule: readonly ScheduleSlot[];
  /** The shop's profile photo (path in the public vendor-photos bucket), when it has one. */
  photoPath?: string | null;
  /** Percent (0 to 50) a Pro vendor ranks higher: "nearest" counts their distance as that much shorter, and they win ties in "top rated". The radius still uses the true distance. */
  boostPercent?: number;
  /** 0 to 100 score from the Master's ranking (migration 0062). Missing means the ranking has not loaded. */
  rankScore?: number;
  /** Points taken off the score for each km of distance (the Master's setting, migration 0071). Missing means the built-in default. */
  distancePoints?: number;
  /** The Master pinned this vendor to the top of the front page. */
  pinned?: boolean;
  /** One of the best in its category and territory by weighted stars (migration 0063): shows the Top rated badge. */
  topRated?: boolean;
  /** The Master put this vendor in a Sponsored spot for now (migration 0066): labelled Sponsored and ranked with the boosted vendors. */
  sponsored?: boolean;
};

export type Bounds = { north: number; south: number; east: number; west: number };
export type SortKey = 'recommended' | 'nearest' | 'top_rated' | 'lowest_price';

/** In Recommended, each km away costs this many score points, so a much closer vendor can still beat a slightly better one far away. */
export const DISTANCE_POINTS_PER_KM = 2;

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
  /** Text typed in Search. A vendor matches when its name contains the text or its category is one of `categoryIds` (the categories whose name contains the text). */
  query?: { text: string; categoryIds: readonly string[] };
  /** Show on map: only these vendors (Favourites, Ordered before). Undefined means every vendor. */
  vendorIds?: readonly string[];
};

const normalizeText = (s: string): string => s.normalize('NFC').trim().toLowerCase();

/** Categories whose name contains the typed text. Empty text matches none (an empty search is no search). */
export const categoriesMatching = (categories: ReadonlyArray<{ id: string; name: string }>, text: string): string[] => {
  const t = normalizeText(text);
  return t === '' ? [] : categories.filter((c) => normalizeText(c.name).includes(t)).map((c) => c.id);
};

export const matchesQuery = (v: Pick<VendorListing, 'name' | 'categoryId'>, q: { text: string; categoryIds: readonly string[] }): boolean => {
  const t = normalizeText(q.text);
  return t === '' || normalizeText(v.name).includes(t) || q.categoryIds.includes(v.categoryId);
};

export type SearchResult = VendorListing & { distanceM: number };

/** Averages are shown only after a minimum number of reviews (design: Reviews). */
export const MIN_REVIEWS_FOR_AVERAGE = 3;
export const displayRating = (v: Pick<VendorListing, 'ratingAverage' | 'reviewCount'>, min = MIN_REVIEWS_FOR_AVERAGE): number | null =>
  v.ratingAverage !== null && v.reviewCount >= min ? Math.round(v.ratingAverage * 10) / 10 : null;

/** The price shops are compared by, in the viewer's currency. */
export const comparePrice = (v: Pick<VendorListing, 'minPriceMinor' | 'comparePriceMinor'>): number | null => (v.comparePriceMinor === undefined ? v.minPriceMinor : v.comparePriceMinor);

const inBounds = (p: GeoPoint, b: Bounds): boolean => p.lat <= b.north && p.lat >= b.south && p.lng <= b.east && p.lng >= b.west;

/** Everything except the category filter, so category counts can follow the other filters. */
const matchesNonCategory = (v: VendorListing, f: SearchFilters): SearchResult | null => {
  if (!v.approved || !isVisibleOnMap(v.online, v.published)) return null;
  if (f.vendorIds && !f.vendorIds.includes(v.id)) return null;
  if (f.query && !matchesQuery(v, f.query)) return null;
  const distanceM = distanceMeters(f.center, v.location);
  if (distanceM > f.radiusM) return null;
  if (f.bounds && !inBounds(v.location, f.bounds)) return null;
  if (f.availableNow && !isAvailableNow(v.online, v.schedule, f.now)) return null;
  if (f.verifiedOnly && !v.verified) return null;
  if (f.minRating !== undefined) {
    const r = displayRating(v);
    if (r === null || r < f.minRating) return null;
  }
  const price = comparePrice(v);
  if (f.kind && !v.kinds.includes(f.kind)) return null;
  if (f.priceMinMinor !== undefined && (price === null || price < f.priceMinMinor)) return null;
  if (f.priceMaxMinor !== undefined && (price === null || price > f.priceMaxMinor)) return null;
  return { ...v, distanceM };
};

const rankDistance = (v: SearchResult): number => v.distanceM * (1 - Math.min(Math.max(v.boostPercent ?? 0, 0), 50) / 100);

const compare = (sort: SortKey) => (a: SearchResult, b: SearchResult): number => {
  const tie = a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
  if (sort === 'recommended') {
    // Pinned first, then boosted (Sponsored), then score with distance still counting.
    const paid = (v: SearchResult): boolean => v.sponsored === true || (v.boostPercent ?? 0) > 0;
    const value = (v: SearchResult): number => (v.rankScore ?? 0) - (v.distanceM / 1000) * (v.distancePoints ?? DISTANCE_POINTS_PER_KM);
    return Number(b.pinned === true) - Number(a.pinned === true) || Number(paid(b)) - Number(paid(a)) || value(b) - value(a) || a.distanceM - b.distanceM || tie;
  }
  if (sort === 'nearest') return rankDistance(a) - rankDistance(b) || a.distanceM - b.distanceM || tie;
  if (sort === 'top_rated') {
    const ra = displayRating(a) ?? -1;
    const rb = displayRating(b) ?? -1;
    return rb - ra || (b.boostPercent ?? 0) - (a.boostPercent ?? 0) || b.reviewCount - a.reviewCount || tie;
  }
  const pa = comparePrice(a) ?? Number.POSITIVE_INFINITY;
  const pb = comparePrice(b) ?? Number.POSITIVE_INFINITY;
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
