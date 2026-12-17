import { describe, expect, it } from 'vitest';
import { searchVendors, type SearchFilters, type VendorListing } from './search';
import { listingsFromRows } from './rows';

const base = (id: string, lat: number, extra: Partial<VendorListing> = {}): VendorListing => ({
  id, name: id, categoryId: 'c', location: { lat, lng: 100.5 }, online: true, published: true, approved: true, verified: false,
  ratingAverage: null, reviewCount: 0, minPriceMinor: 100, kinds: ['service'], schedule: [], ...extra,
});
const filters: SearchFilters = { center: { lat: 13.75, lng: 100.5 }, radiusM: 5000, categoryIds: [], availableNow: false, verifiedOnly: false, sort: 'recommended', now: { weekday: 1, minutes: 600 } };
const order = (vs: VendorListing[]) => searchVendors(vs, filters).map((r) => r.id);

describe('Recommended sort', () => {
  it('puts pinned first, then boosted, then the best score', () => {
    const vs = [base('score-high', 13.751, { rankScore: 90 }), base('pinned', 13.76, { rankScore: 10, pinned: true }), base('boosted', 13.755, { rankScore: 20, boostPercent: 10 }), base('score-low', 13.751, { rankScore: 30 })];
    expect(order(vs)).toEqual(['pinned', 'boosted', 'score-high', 'score-low']);
  });
  it('ranks a Sponsored vendor with the boosted ones: below Pinned, above the best score', () => {
    const vs = [base('best', 13.751, { rankScore: 95 }), base('sponsored', 13.76, { rankScore: 5, sponsored: true }), base('pinned', 13.77, { rankScore: 1, pinned: true })];
    expect(order(vs)).toEqual(['pinned', 'sponsored', 'best']);
  });
  it('lets a much closer vendor beat a slightly better one far away, and falls back to distance with no scores', () => {
    expect(order([base('far-good', 13.78, { rankScore: 70 }), base('near-ok', 13.751, { rankScore: 66 })])).toEqual(['near-ok', 'far-good']);
    expect(order([base('far', 13.78), base('near', 13.751)])).toEqual(['near', 'far']);
  });
  it('reads score and pin from the rank rows, and a shop with no row is unpinned', () => {
    const vendors = [{ id: '11111111-1111-4111-8111-111111111111', shop_name: 'A', category_id: 'c', lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [] }];
    const [l] = listingsFromRows(vendors, [], [], undefined, [{ id: '11111111-1111-4111-8111-111111111111', score: 72.5, pinned: true }]);
    expect(l).toMatchObject({ rankScore: 72.5, pinned: true, sponsored: false });
    expect(listingsFromRows(vendors, [])[0]).toMatchObject({ pinned: false });
  });
});
