import { useMemo, useState } from 'react';
import { categoriesMatching, categoryCounts, searchVendors, toggleCategory, type Bounds, type SearchFilters, type SortKey, type VendorListing } from '@lelelolo/discovery';
import { majorToMinor, type GeoPoint } from '@lelelolo/types';

export const RADIUS_STEPS_M = [1000, 3000, 5000, 10000, 20000] as const;
export const RATING_STEPS = [3, 4, 4.5] as const;
export const PRICE_STEPS = [300, 500, 1000, 2000] as const;

const nowParts = () => {
  const d = new Date();
  return { weekday: d.getDay(), minutes: d.getHours() * 60 + d.getMinutes() };
};

export type LookAroundOptions = {
  /** Text typed in Search (route parameter q). Needs `categories` to match category names too. */
  query?: string;
  categories?: ReadonlyArray<{ id: string; name: string }>;
  /** Show on map: only these vendors. Keep the same array between renders. */
  vendorIds?: readonly string[];
};

/** `initialCategoryIds` pre-selects categories (a service tile on Home opens Look Around on that one category). */
export const useLookAround = (vendors: readonly VendorListing[], center: GeoPoint, initialCategoryIds: readonly string[] = [], options: LookAroundOptions = {}) => {
  const { query, categories, vendorIds } = options;
  const [categoryIds, setCategoryIds] = useState<string[]>(() => [...initialCategoryIds]);
  const [radiusM, setRadiusM] = useState<number>(5000);
  const [availableNow, setAvailableNow] = useState(false);
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [minRating, setMinRating] = useState<number | undefined>(undefined);
  const [kind, setKind] = useState<'service' | 'product' | undefined>(undefined);
  const [priceMaxMajor, setPriceMaxMajor] = useState<number | undefined>(undefined);
  const [sort, setSort] = useState<SortKey>('recommended');
  const [bounds, setBounds] = useState<Bounds | undefined>(undefined);

  const filters: SearchFilters = useMemo(
    () => ({
      center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxMinor: priceMaxMajor === undefined ? undefined : majorToMinor(priceMaxMajor), sort, now: nowParts(),
      query: query && query.trim() !== '' ? { text: query, categoryIds: categoriesMatching(categories ?? [], query) } : undefined,
      vendorIds,
    }),
    [center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxMajor, sort, query, categories, vendorIds],
  );
  const results = useMemo(() => searchVendors(vendors, filters), [vendors, filters]);
  const counts = useMemo(() => categoryCounts(vendors, filters), [vendors, filters]);

  return {
    filters, results, counts,
    setRadiusM, setAvailableNow, setVerifiedOnly, setSort, setBounds, setMinRating, setKind, setPriceMaxMajor, priceMaxMajor,
    clearFilters: () => { setMinRating(undefined); setKind(undefined); setPriceMaxMajor(undefined); setAvailableNow(false); setVerifiedOnly(false); },
    toggle: (id: string) => setCategoryIds((c) => toggleCategory(c, id)),
    selectAll: (ids: readonly string[]) => setCategoryIds([...ids]),
    clear: () => setCategoryIds([]),
  };
};
