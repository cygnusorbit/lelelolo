import { describe, expect, it } from 'vitest';
import { categoryCounts, displayRating, searchVendors, toggleCategory, type SearchFilters, type VendorListing } from './search';
import { clusterPins } from './cluster';

const plumbing = '00000000-0000-4000-8000-000000000101';
const clean = 'cat-clean';
const base = (o: Partial<VendorListing> & { id: string }): VendorListing => ({
  name: o.id, categoryId: plumbing, location: { lat: 13.75, lng: 100.5 }, online: true, published: true, approved: true, verified: false,
  ratingAverage: 4.5, reviewCount: 10, minPriceMinor: 30000, kinds: ['service'],
  schedule: [{ weekday: 1, start: '00:00', end: '23:59' }], ...o,
});
const filters = (o: Partial<SearchFilters> = {}): SearchFilters => ({
  center: { lat: 13.75, lng: 100.5 }, radiusM: 5000, categoryIds: [], availableNow: false, verifiedOnly: false, sort: 'nearest',
  now: { weekday: 1, minutes: 600 }, ...o,
});
const near = (km: number) => ({ lat: 13.75 + km / 111, lng: 100.5 });

describe('searchVendors', () => {
  const vendors = [
    base({ id: 'a', location: near(1) }),
    base({ id: 'b', location: near(3), categoryId: clean, ratingAverage: 5, reviewCount: 4, minPriceMinor: 10000, verified: true }),
    base({ id: 'far', location: near(20) }),
    base({ id: 'offline', online: false }),
    base({ id: 'draft', published: false }),
    base({ id: 'pending', approved: false }),
    base({ id: 'new', location: near(2), ratingAverage: 5, reviewCount: 1, minPriceMinor: null, kinds: ['product'] }),
  ];
  it('hides offline, unpublished, unapproved and out-of-radius vendors', () => {
    expect(searchVendors(vendors, filters()).map((v) => v.id)).toEqual(['a', 'new', 'b']);
  });
  it('multi-select categories; empty selection means all', () => {
    expect(searchVendors(vendors, filters({ categoryIds: [clean] })).map((v) => v.id)).toEqual(['b']);
    expect(searchVendors(vendors, filters({ categoryIds: [clean, plumbing] }))).toHaveLength(3);
  });
  it('sorts nearest, top rated (ignores averages under 3 reviews), lowest price (no price last)', () => {
    expect(searchVendors(vendors, filters({ sort: 'top_rated' })).map((v) => v.id)).toEqual(['b', 'a', 'new']);
    expect(searchVendors(vendors, filters({ sort: 'lowest_price' })).map((v) => v.id)).toEqual(['b', 'a', 'new']);
  });
  it('filters: verified, min rating, kind, price range, available now', () => {
    expect(searchVendors(vendors, filters({ verifiedOnly: true })).map((v) => v.id)).toEqual(['b']);
    expect(searchVendors(vendors, filters({ minRating: 4.8 })).map((v) => v.id)).toEqual(['b']);
    expect(searchVendors(vendors, filters({ kind: 'product' })).map((v) => v.id)).toEqual(['new']);
    expect(searchVendors(vendors, filters({ priceMinMinor: 20000, priceMaxMinor: 40000 })).map((v) => v.id)).toEqual(['a']);
    expect(searchVendors(vendors, filters({ availableNow: true, now: { weekday: 3, minutes: 600 } }))).toHaveLength(0);
  });
  it('the visible map area restricts results', () => {
    const none = { north: 13.755, south: 13.74, east: 100.51, west: 100.49 }; // a is at 13.759, outside
    expect(searchVendors(vendors, filters({ bounds: none })).map((v) => v.id)).toEqual([]);
    const onlyA = { north: 13.762, south: 13.74, east: 100.51, west: 100.49 }; // a (13.759) in, new (13.768) out
    expect(searchVendors(vendors, filters({ bounds: onlyA })).map((v) => v.id)).toEqual(['a']);
    const wide = { north: 13.8, south: 13.7, east: 100.6, west: 100.4 };
    expect(searchVendors(vendors, filters({ bounds: wide }))).toHaveLength(3);
  });
  it('is deterministic on ties', () => {
    const tied = [base({ id: 'z' }), base({ id: 'm' }), base({ id: 'c' })];
    expect(searchVendors(tied, filters()).map((v) => v.id)).toEqual(['c', 'm', 'z']);
  });
});

describe('categoryCounts', () => {
  const vendors = [base({ id: 'a' }), base({ id: 'b' }), base({ id: 'c', categoryId: clean }), base({ id: 'off', online: false }), base({ id: 'far', location: { lat: 14.5, lng: 100.5 } })];
  it('counts only online, published vendors inside the radius', () => {
    expect(categoryCounts(vendors, filters())).toEqual({ [plumbing]: 2, [clean]: 1 });
  });
  it('counts follow the radius and ignore the category selection itself', () => {
    expect(categoryCounts(vendors, filters({ radiusM: 100000 }))[plumbing]).toBe(3);
    expect(categoryCounts(vendors, filters({ categoryIds: [clean] }))).toEqual({ [plumbing]: 2, [clean]: 1 });
  });
  it('counts follow other filters', () => {
    expect(categoryCounts(vendors, filters({ verifiedOnly: true }))).toEqual({});
  });
});

describe('displayRating and toggleCategory', () => {
  it('hides averages below the minimum review count and rounds to one decimal', () => {
    expect(displayRating({ ratingAverage: 5, reviewCount: 2 })).toBeNull();
    expect(displayRating({ ratingAverage: 4.46, reviewCount: 3 })).toBe(4.5);
    expect(displayRating({ ratingAverage: null, reviewCount: 50 })).toBeNull();
  });
  it('toggles a category on and off', () => {
    expect(toggleCategory([], 'x')).toEqual(['x']);
    expect(toggleCategory(['x', 'y'], 'x')).toEqual(['y']);
  });
});

describe('clusterPins', () => {
  const pins = [{ location: { lat: 13.75, lng: 100.5 } }, { location: { lat: 13.7501, lng: 100.5001 } }, { location: { lat: 14.5, lng: 101 } }];
  it('merges nearby pins when zoomed out and separates them when zoomed in', () => {
    expect(clusterPins(pins, 8)).toHaveLength(2);
    expect(clusterPins(pins, 20)).toHaveLength(3);
  });
  it('keeps every pin exactly once', () => {
    expect(clusterPins(pins, 8).reduce((n, c) => n + c.members.length, 0)).toBe(3);
  });
});
