import { describe, expect, it } from 'vitest';
import { OfferCardRowSchema, toOfferCard, PublicShopSchema, couponProblem, emptyCouponDraft, isSoldOut, sortBySection, toOfferFront, placeOrderRpcArgs, PlaceOrderInputSchema } from './index';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const ID2 = '123e4567-e89b-12d3-a456-426614174002';

describe('shop front helpers', () => {
  it('reads the public shop with or without the new logo, banner and verified fields', () => {
    const base = { id: ID, shop_name: 'Fix', description: null, address: null, comes_to_you: true, online: false, schedule: [], profile_photo_path: null, rating: null, sections: [], offers: [] };
    expect(PublicShopSchema.parse(base).verified).toBeUndefined();
    const full = PublicShopSchema.parse({ ...base, logo_path: 'a/l.jpg', banner_path: null, verified: true });
    expect(full).toMatchObject({ logo_path: 'a/l.jpg', banner_path: null, verified: true });
  });
  it('sold out means switched off or no stock left; uncounted items never run out', () => {
    expect(isSoldOut(true, null)).toBe(false);
    expect(isSoldOut(true, 2)).toBe(false);
    expect(isSoldOut(true, 0)).toBe(true);
    expect(isSoldOut(false, 5)).toBe(true);
  });
  it('reads offers from an older database', () => {
    expect(toOfferFront({ id: ID, type: 'product', title: 'Tap', price_minor: 100 }).type).toBe('product');
    expect(toOfferFront({ id: ID, title: 'Tap', price_minor: 100 })).toMatchObject({ type: 'service', sectionId: null, stock: null, available: true, soldOut: false });
  });
  it('orders offers by section, then name, with unsectioned items last', () => {
    const sections = [{ id: ID, title: 'A', sort: 1 }, { id: ID2, title: 'B', sort: 2 }];
    const offers = [{ sectionId: null, title: 'z' }, { sectionId: ID2, title: 'b' }, { sectionId: ID, title: 'y' }, { sectionId: ID, title: 'x' }];
    expect(sortBySection(offers, sections).map((o) => o.title)).toEqual(['x', 'y', 'b', 'z']);
  });
  it('checks the coupon form', () => {
    expect(couponProblem(emptyCouponDraft)).toBe('shop.err.couponCode');
    expect(couponProblem({ ...emptyCouponDraft, code: 'SAVE10', value: '95' })).toBe('shop.err.couponValue');
    expect(couponProblem({ ...emptyCouponDraft, code: 'SAVE10', value: '10', maxUses: '0' })).toBe('shop.err.couponUses');
    expect(couponProblem({ ...emptyCouponDraft, code: 'SAVE10', value: '10', minTotalMajor: '-5' })).toBe('shop.err.couponMin');
    expect(couponProblem({ code: 'SAVE10', kind: 'amount', value: '50', minTotalMajor: '300', maxUses: '20' })).toBeNull();
  });
  it('sends fulfilment and coupon with the order', () => {
    const parsed = PlaceOrderInputSchema.parse({ vendorId: ID, items: [{ offerId: ID2, quantity: 1 }], startMs: null, paymentMethod: 'cash', fulfilment: 'pickup', coupon: ' save10 ' });
    expect(placeOrderRpcArgs(parsed)).toMatchObject({ p_fulfilment: 'pickup', p_coupon: 'save10' });
    const plain = PlaceOrderInputSchema.parse({ vendorId: ID, items: [{ offerId: ID2, quantity: 1 }], startMs: null, paymentMethod: 'cash' });
    expect(placeOrderRpcArgs(plain)).toMatchObject({ p_fulfilment: 'at_my_place', p_coupon: null });
  });
  it('reads an Offer card row from the database', () => {
    const row = { offer_id: ID, vendor_id: ID2, shop_name: 'Shop', title: 'Fix tap', price_minor: 30000, currency: 'USD', discount_price_minor: 20000, discount_ends_on: null, photo_path: null, discount_percent: 33, distance_m: 455 };
    expect(toOfferCard(OfferCardRowSchema.parse(row))).toEqual({ offerId: ID, vendorId: ID2, categoryId: null, shopName: 'Shop', title: 'Fix tap', priceMinor: 30000, payMinor: 20000, currency: 'USD', discountPercent: 33, photoPath: null, distanceM: 455 });
    expect(toOfferCard(OfferCardRowSchema.parse({ ...row, distance_m: null, discount_percent: undefined })).distanceM).toBeNull();
    expect(OfferCardRowSchema.safeParse({ ...row, discount_price_minor: 'x' }).success).toBe(false);
  });
  it('validates the public shop shape', () => {
    const shop = { id: ID, shop_name: 'Shop', description: null, address: null, comes_to_you: true, online: true, schedule: [], profile_photo_path: null, rating: null, sections: [], offers: [] };
    expect(PublicShopSchema.safeParse(shop).success).toBe(true);
    expect(PublicShopSchema.safeParse({ ...shop, offers: [{ id: 'x' }] }).success).toBe(false);
  });
});
