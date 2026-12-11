import { describe, expect, it } from 'vitest';
import { listingsFromRows } from './rows';
import { displayRating } from './search';

const id = (n: number) => `123e4567-e89b-12d3-a456-42661417400${n}`;
const row = (n: number) => ({ id: id(n), shop_name: `Shop ${n}`, category_id: id(9), lat: 13.75, lng: 100.5, online: true, published: true, approved: true, schedule: [] });

describe('listingsFromRows with ratings', () => {
  it('carries each shop rating and review count', () => {
    const [a, b] = listingsFromRows([row(1), row(2)], [], [{ vendor_id: id(1), review_count: 5, rating_average: 4.6 }]);
    expect(a).toMatchObject({ ratingAverage: 4.6, reviewCount: 5 });
    expect(b).toMatchObject({ ratingAverage: null, reviewCount: 0 });
  });
  it('shows no star average until the shop has enough reviews', () => {
    const [few, enough] = listingsFromRows([row(1), row(2)], [], [{ vendor_id: id(1), review_count: 2, rating_average: 5 }, { vendor_id: id(2), review_count: 3, rating_average: 4.25 }]);
    expect(few && displayRating(few)).toBeNull();
    expect(enough && displayRating(enough)).toBe(4.3);
  });
  it('ignores ratings of shops that are not listed', () => {
    expect(listingsFromRows([row(1)], [], [{ vendor_id: id(7), review_count: 9, rating_average: 5 }])[0]?.reviewCount).toBe(0);
  });
});
