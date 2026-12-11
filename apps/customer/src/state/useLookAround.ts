import { useMemo, useState } from 'react';
import { categoryCounts, searchVendors, toggleCategory, type Bounds, type SearchFilters, type SortKey, type VendorListing } from '@lelelolo/discovery';
import type { GeoPoint } from '@lelelolo/types';

export const RADIUS_STEPS_M = [1000, 3000, 5000, 10000, 20000] as const;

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
  const [sort, setSort] = useState<SortKey>('nearest');
  const [bounds, setBounds] = useState<Bounds | undefined>(undefined);

  const filters: SearchFilters = useMemo(
    () => ({ center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, sort, now: nowParts() }),
    [center, radiusM, bounds, categoryIds, availableNow, verifiedOnly, sort],
  );
  const results = useMemo(() => searchVendors(vendors, filters), [vendors, filters]);
  const counts = useMemo(() => categoryCounts(vendors, filters), [vendors, filters]);

  return {
    filters, results, counts,
    setRadiusM, setAvailableNow, setVerifiedOnly, setSort, setBounds,
    toggle: (id: string) => setCategoryIds((c) => toggleCategory(c, id)),
    selectAll: (ids: readonly string[]) => setCategoryIds([...ids]),
    clear: () => setCategoryIds([]),
  };
};
