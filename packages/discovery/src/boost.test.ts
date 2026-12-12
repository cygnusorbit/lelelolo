import { describe, expect, it } from 'vitest';
import { searchVendors, type SearchFilters, type VendorListing } from './search';
import { listingsFromRows } from './rows';

const base = (id: string, lat: number, extra: Partial<VendorListing> = {}): VendorListing => ({
  id, name: id, categoryId: 'c', location: { lat, lng: 100.5 }, online: true, published: true, approved: true, verified: false,
  ratingAverage: 4.5, reviewCount: 10, minPriceMinor: 100, kinds: ['service'], schedule: [], ...extra,
});
const filters = (sort: SearchFilters['sort']): SearchFilters => ({ center: { lat: 13.75, lng: 100.5 }, radiusM: 5000, categoryIds: [], availableNow: false, verifiedOnly: false, sort, now: { weekday: 1, minutes: 600 } });

describe('search boost', () => {
  it('counts a boosted provider as closer, but only inside the real radius and never for the shown distance', () => {
    const near = base('a-near', 13.752); // about 220 m
    const far = base('b-far', 13.7535, { boostPercent: 50 }); // about 390 m, ranks as about 195 m
    const out = searchVendors([near, far], filters('nearest'));
    expect(out.map((r) => r.id)).toEqual(['b-far', 'a-near']);
    expect(out[0]?.distanceM).toBeGreaterThan(out[1]?.distanceM ?? 0);
    const outside = base('c-out', 13.80, { boostPercent: 50 }); // about 5.5 km: still outside 5 km
    expect(searchVendors([outside], filters('nearest'))).toHaveLength(0);
  });
  it('wins ties in top rated, but never beats a better rating', () => {
    const plain = base('a', 13.751);
    const pro = base('b', 13.752, { boostPercent: 20 });
    expect(searchVendors([plain, pro], filters('top_rated')).map((r) => r.id)).toEqual(['b', 'a']);
    const better = base('c', 13.753, { ratingAverage: 4.9 });
    expect(searchVendors([pro, better], filters('top_rated')).map((r) => r.id)).toEqual(['c', 'b']);
  });
  it('is ignored for lowest price, and a value above 50 counts as 50', () => {
    const cheap = base('a', 13.751, { minPriceMinor: 100 });
    const dear = base('b', 13.752, { minPriceMinor: 900, boostPercent: 50 });
    expect(searchVendors([dear, cheap], filters('lowest_price')).map((r) => r.id)).toEqual(['a', 'b']);
    const over = base('o', 13.7535, { boostPercent: 500 });
    expect(searchVendors([base('n', 13.7523), over], filters('nearest')).map((r) => r.id)).toEqual(['o', 'n']);
  });
  it('is set from the boost list when rows are read', () => {
    const row = (id: string) => ({ id, shop_name: id, category_id: 'c', lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [] });
    const out = listingsFromRows([row('a'), row('b')], [], [], { percent: 20, ids: ['b'] });
    expect(out.map((v) => v.boostPercent)).toEqual([0, 20]);
    expect(listingsFromRows([row('a')], []).map((v) => v.boostPercent)).toEqual([0]);
  });
});
