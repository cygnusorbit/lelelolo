import { describe, expect, it } from 'vitest';
import { listingsFromRows } from './rows';
import { searchVendors, type SearchFilters } from './search';

const id = (n: number) => `00000000-0000-4000-8000-00000000000${n}`;
const vendor = (n: number) => ({ id: id(n), shop_name: `Shop ${n}`, category_id: id(9), lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [] });
const offers = [{ vendor_id: id(1), price_minor: 30000, currency: 'THB' }, { vendor_id: id(2), price_minor: 500, currency: 'USD' }, { vendor_id: id(3), price_minor: 100, currency: 'EUR' }];
const list = listingsFromRows([vendor(1), vendor(2), vendor(3)], offers, [], undefined, [], { currency: 'THB', rates: new Map([['USD', 1], ['THB', 32]]) });
const filters = (x: Partial<SearchFilters>): SearchFilters => ({ center: { lat: 13.75, lng: 100.5 }, radiusM: 5000, categoryIds: [], availableNow: false, verifiedOnly: false, sort: 'lowest_price', now: { weekday: 1, minutes: 600 }, ...x });

describe('shops with different currencies', () => {
  it('keep their own price and are compared in the currency of the customer', () => {
    expect(list.map((v) => [v.minPriceMinor, v.currency, v.comparePriceMinor])).toEqual([[30000, 'THB', 30000], [500, 'USD', 16000], [100, 'EUR', null]]);
    expect(searchVendors(list, filters({})).map((v) => v.id)).toEqual([id(2), id(1), id(3)]); // no rate: last
  });
  it('the price filter uses the compared price, and leaves out a shop whose price cannot be compared', () => {
    expect(searchVendors(list, filters({ priceMaxMinor: 20000 })).map((v) => v.id)).toEqual([id(2)]);
  });
});
