import { useMemo, useState } from 'react';
import { categoryCounts, searchVendors, toggleCategory, type Bounds, type SearchFilters, type SortKey, type VendorListing } from '@lelelolo/discovery';
import type { GeoPoint } from '@lelelolo/types';

export const RADIUS_STEPS_M = [1000, 3000, 5000, 10000, 20000] as const;
export const RATING_STEPS = [3, 4, 4.5] as const;
export const PRICE_STEPS_BAHT = [300, 500, 1000, 2000] as const;

const nowParts = () => {
  const d = new Date();
  return { weekday: d.getDay(), minutes: d.getHours() * 60 + d.getMinutes() };
};

/** `initialCategoryIds` pre-selects categories (a service tile on Home opens Look Around on that one category). */
export const useLookAround = (vendors: readonly VendorListing[], center: GeoPoint, initialCategoryIds: readonly string[] = []) => {
  const [categoryIds, setCategoryIds] = useState<string[]>(() => [...initialCategoryIds]);
  const [radiusM, setRadiusM] = useState<number>(5000);
  const [availableNow, setAvailableNow] = useState(false);
  const [verifiedOnly, setVerifiedOnly] = useState(false);
  const [minRating, setMinRating] = useState<number | undefined>(undefined);
  const [kind, setKind] = useState<'service' | 'product' | undefined>(undefined);
  const [priceMaxBaht, setPriceMaxBaht] = useState<number | undefined>(undefined);
  const [sort, setSort] = useState<SortKey>('nearest');
  const [bounds, setBounds] = useState<Bounds | undefined>(undefined);

  const filters: SearchFilters = useMemo(
    () => ({ center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxMinor: priceMaxBaht === undefined ? undefined : priceMaxBaht * 100, sort, now: nowParts() }),
    [center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, minRating, kind, priceMaxBaht, sort],
  );
  const results = useMemo(() => searchVendors(vendors, filters), [vendors, filters]);
  const counts = useMemo(() => categoryCounts(vendors, filters), [vendors, filters]);

  return {
    filters, results, counts,
    setRadiusM, setAvailableNow, setVerifiedOnly, setSort, setBounds, setMinRating, setKind, setPriceMaxBaht, priceMaxBaht,
    clearFilters: () => { setMinRating(undefined); setKind(undefined); setPriceMaxBaht(undefined); setAvailableNow(false); setVerifiedOnly(false); },
    toggle: (id: string) => setCategoryIds((c) => toggleCategory(c, id)),
    selectAll: (ids: readonly string[]) => setCategoryIds([...ids]),
    clear: () => setCategoryIds([]),
  };
};
