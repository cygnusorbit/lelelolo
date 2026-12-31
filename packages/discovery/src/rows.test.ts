import { describe, expect, it } from 'vitest';
import { listingsFromRows, VendorRowSchema } from './rows';

const id = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;
const row = (n: number, over: Record<string, unknown> = {}) => ({ id: id(n), shop_name: `Shop ${n}`, category_id: id(9), lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [], ...over });

describe('listingsFromRows', () => {
  it('uses the lowest offer price and leaves ratings empty', () => {
    const [l] = listingsFromRows([row(1)], [{ vendor_id: id(1), price_minor: 50000 }, { vendor_id: id(1), price_minor: 30000 }, { vendor_id: id(2), price_minor: 1 }]);
    expect(l).toMatchObject({ name: 'Shop 1', minPriceMinor: 30000, ratingAverage: null, reviewCount: 0, verified: false, location: { lat: 13.75, lng: 100.5 } });
  });
  it('a shop with damaged opening hours has no hours, and the other shops still load', () => {
    const good = [{ weekday: 1, start: '09:00', end: '18:00' }];
    const rows = VendorRowSchema.array().parse([row(1, { schedule: [{ day: 1, open: '09:00', close: '18:00' }] }), row(2, { schedule: good })]);
    expect(rows.map((r) => r.schedule)).toEqual([[], good]);
  });
  it('has no price when the provider has no offers', () => {
    expect(listingsFromRows([row(1)], [])[0]?.minPriceMinor).toBeNull();
  });
  it('skips providers that have no category or no location', () => {
    expect(listingsFromRows([row(1, { category_id: null }), row(2, { lat: null }), row(3, { lng: null }), row(4)], []).map((l) => l.id)).toEqual([id(4)]);
  });
  it('reads the verified flag and the kinds of offers', () => {
    const [a, b, c] = listingsFromRows(
      [row(1, { verified: true }), row(2), row(3)],
      [{ vendor_id: id(1), price_minor: 1, type: 'product' }, { vendor_id: id(1), price_minor: 2, type: 'service' }, { vendor_id: id(2), price_minor: 3, type: 'voucher' }],
    );
    expect(a).toMatchObject({ verified: true });
    expect([...(a?.kinds ?? [])].sort()).toEqual(['product', 'service']);
    expect(b).toMatchObject({ verified: false, kinds: ['service'] });
    expect(c?.kinds).toEqual(['service']);
  });
});
