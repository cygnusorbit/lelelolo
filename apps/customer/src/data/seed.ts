// SEED DATA ONLY: placeholder vendors so Look Around can be tried before Supabase is connected (Phase 3+).
import type { VendorListing } from '@lelelolo/discovery';

export { seedCategories as categories, type CategoryInfo } from '@lelelolo/types';

export const DEFAULT_CENTER = { lat: 13.7563, lng: 100.5018 }; // Bangkok

const allDay = [0, 1, 2, 3, 4, 5, 6].map((weekday) => ({ weekday, start: '08:00', end: '20:00' }));
const v = (id: string, name: string, categoryId: string, dLat: number, dLng: number, extra: Partial<VendorListing> = {}): VendorListing => ({
  id, name, categoryId, location: { lat: DEFAULT_CENTER.lat + dLat, lng: DEFAULT_CENTER.lng + dLng },
  online: true, published: true, approved: true, verified: false, ratingAverage: 4.6, reviewCount: 12,
  minPriceMinor: 30000, kinds: ['service'], schedule: allDay, ...extra,
});

export const seedVendors: readonly VendorListing[] = [
  v('v1', 'Somchai Plumbing', '00000000-0000-4000-8000-000000000101', 0.004, 0.003, { verified: true, minPriceMinor: 35000 }),
  v('v2', 'Aroon Pipe Fix', '00000000-0000-4000-8000-000000000101', -0.01, 0.006, { ratingAverage: 4.2, reviewCount: 5, minPriceMinor: 25000 }),
  v('v3', 'Clean Home BKK', '00000000-0000-4000-8000-000000000102', 0.012, -0.004, { minPriceMinor: 80000, verified: true }),
  v('v4', 'Nok Cleaners', '00000000-0000-4000-8000-000000000102', -0.002, -0.012, { ratingAverage: 5, reviewCount: 1, minPriceMinor: 60000 }),
  v('v5', 'Bright Spark Electric', '00000000-0000-4000-8000-000000000103', 0.02, 0.015, { minPriceMinor: 45000 }),
  v('v6', 'Smile Dental', '00000000-0000-4000-8000-000000000104', -0.018, 0.01, { minPriceMinor: 120000, verified: true, kinds: ['service'] }),
  v('v7', 'Offline Plumber', '00000000-0000-4000-8000-000000000101', 0.001, 0.001, { online: false }),
];
