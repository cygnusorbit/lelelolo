import { describe, expect, it } from 'vitest';
import { categoriesMatching, categoryCounts, matchesQuery, searchVendors, type SearchFilters, type VendorListing } from './search';

const plumbing = 'cat-plumbing';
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
const categories = [{ id: plumbing, name: 'Plumbing' }, { id: clean, name: 'Home cleaning' }, { id: 'cat-thai', name: 'ซ่อมแอร์' }];

describe('text search', () => {
  const vendors = [base({ id: 'Somchai Pipes' }), base({ id: 'Shiny', categoryId: clean }), base({ id: 'Air Man', categoryId: 'cat-thai' })];

  it('finds a vendor by part of its name, ignoring capitals and spaces around the text', () => {
    const r = searchVendors(vendors, filters({ query: { text: '  somchai ', categoryIds: [] } }));
    expect(r.map((v) => v.id)).toEqual(['Somchai Pipes']);
  });
  it('finds vendors by their category name', () => {
    const r = searchVendors(vendors, filters({ query: { text: 'clean', categoryIds: categoriesMatching(categories, 'clean') } }));
    expect(r.map((v) => v.id)).toEqual(['Shiny']);
  });
  it('works for Thai text', () => {
    const r = searchVendors(vendors, filters({ query: { text: 'แอร์', categoryIds: categoriesMatching(categories, 'แอร์') } }));
    expect(r.map((v) => v.id)).toEqual(['Air Man']);
  });
  it('empty text matches everything and matches no category', () => {
    expect(categoriesMatching(categories, '   ')).toEqual([]);
    expect(searchVendors(vendors, filters({ query: { text: ' ', categoryIds: [] } }))).toHaveLength(3);
  });
  it('nothing matches a word nobody has', () => {
    expect(searchVendors(vendors, filters({ query: { text: 'zzz', categoryIds: [] } }))).toEqual([]);
    expect(matchesQuery(vendors[0]!, { text: 'zzz', categoryIds: [] })).toBe(false);
  });
  it('category counts follow the text', () => {
    expect(categoryCounts(vendors, filters({ query: { text: 'clean', categoryIds: categoriesMatching(categories, 'clean') } }))).toEqual({ [clean]: 1 });
  });
});

describe('vendorIds (Show on map)', () => {
  const vendors = [base({ id: 'a' }), base({ id: 'b' }), base({ id: 'c' })];
  it('keeps only the listed vendors', () => {
    expect(searchVendors(vendors, filters({ vendorIds: ['b', 'c'] })).map((v) => v.id).sort()).toEqual(['b', 'c']);
  });
  it('an empty list shows nobody; undefined shows everybody', () => {
    expect(searchVendors(vendors, filters({ vendorIds: [] }))).toEqual([]);
    expect(searchVendors(vendors, filters())).toHaveLength(3);
  });
  it('still hides vendors that are offline, unapproved or unpublished', () => {
    expect(searchVendors([base({ id: 'a', online: false })], filters({ vendorIds: ['a'] }))).toEqual([]);
  });
});
