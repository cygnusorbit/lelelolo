import { describe, expect, it } from 'vitest';
import { discountProblem, offerPrice, toOfferFront } from './index';

describe('offer price', () => {
  it('charges the normal price without a discount', () => {
    expect(offerPrice(30000, null, null, '2026-12-16')).toEqual({ normalMinor: 30000, payMinor: 30000, discounted: false, percent: null });
    expect(offerPrice(30000, undefined, undefined, '2026-12-16').discounted).toBe(false);
  });
  it('charges the discount through its last day, then the normal price', () => {
    expect(offerPrice(30000, 20000, null, '2026-12-16')).toEqual({ normalMinor: 30000, payMinor: 20000, discounted: true, percent: 33 });
    expect(offerPrice(30000, 20000, '2026-12-16', '2026-12-16').payMinor).toBe(20000);
    expect(offerPrice(30000, 20000, '2026-12-15', '2026-12-16').payMinor).toBe(30000);
  });
  it('ignores a discount that is not below the normal price', () => {
    expect(offerPrice(30000, 30000, null, '2026-12-16').discounted).toBe(false);
    expect(offerPrice(30000, 40000, null, '2026-12-16').discounted).toBe(false);
  });
  it('wants the discount below the normal price when a Vendor types it', () => {
    expect(discountProblem(30000, null)).toBeNull();
    expect(discountProblem(30000, 29999)).toBeNull();
    expect(discountProblem(30000, 30000)).not.toBeNull();
  });
  it('the shop front offer carries what to charge today', () => {
    const row = { id: '123e4567-e89b-12d3-a456-426614174000', title: 'Fix tap', price_minor: 30000, discount_price_minor: 15000, discount_ends_on: null };
    expect(toOfferFront(row)).toMatchObject({ priceMinor: 30000, payMinor: 15000, discountPercent: 50 });
    expect(toOfferFront({ ...row, discount_price_minor: null })).toMatchObject({ priceMinor: 30000, payMinor: 30000, discountPercent: null });
  });
});
