import { describe, expect, it } from 'vitest';
import { MessageRowSchema, toMessageView, MAX_CHAT_PHOTOS } from './orderView';
import { DEFAULT_ALERT_RADIUS_M, FavouriteRowSchema, alertFor, placeAlertRadii, radiusFor, toFavouriteView, toPlaceAlert, PlaceAlertRowSchema } from './alerts';
import { friendlyOrderError } from './orderView';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const OTHER = '123e4567-e89b-12d3-a456-426614174002';
const msg = (extra: Record<string, unknown>) => MessageRowSchema.parse({ id: ID, conversation_id: ID, sender_id: ID, body: 'hi', created_at: '2026-12-12T01:00:00Z', ...extra });

describe('message photos', () => {
  it('lists every photo, in order, and falls back to the old single photo', () => {
    expect(toMessageView(msg({ image_paths: ['a', 'b'], image_path: 'a' })).imagePaths).toEqual(['a', 'b']);
    expect(toMessageView(msg({ image_path: 'old' })).imagePaths).toEqual(['old']);
    expect(toMessageView(msg({ image_paths: [] })).imagePaths).toEqual([]);
    expect(toMessageView(msg({ image_paths: null, image_path: null })).imagePaths).toEqual([]);
  });
  it('the limit is four, as in the database', () => { expect(MAX_CHAT_PHOTOS).toBe(4); });
});

describe('favourite and place alerts', () => {
  it('reads the three switches of a favourite', () => {
    const v = toFavouriteView(FavouriteRowSchema.parse({ vendor_id: ID, notify: true, notify_offer: false, notify_coupon: true }));
    expect(v).toEqual({ vendorId: ID, notify: true, alerts: { online: true, offer: false, coupon: true } });
  });
  it('finds an alert by place and category, and the distance already chosen for a place', () => {
    const a = toPlaceAlert(PlaceAlertRowSchema.parse({ id: ID, place_id: ID, category_id: OTHER, radius_m: 5000 }));
    expect(alertFor([a], ID, OTHER)).toBe(a);
    expect(alertFor([a], ID, ID)).toBeUndefined();
    expect(radiusFor([a], ID)).toBe(5000);
    expect(radiusFor([a], OTHER)).toBe(DEFAULT_ALERT_RADIUS_M);
  });
  it('offers only distances the database accepts (500 m to 20 km), and the default is one of them', () => {
    for (const r of placeAlertRadii) { expect(r).toBeGreaterThanOrEqual(500); expect(r).toBeLessThanOrEqual(20000); }
    expect(placeAlertRadii).toContain(DEFAULT_ALERT_RADIUS_M);
  });
  it('turns the new database messages into words', () => {
    for (const m of ['this is not your chat', 'add this shop to your favourites first', 'place not found', 'category not found', 'the distance must be between 500 m and 20 km', 'you can have up to 10 place alerts']) {
      expect(friendlyOrderError(m)).not.toBe(m);
    }
  });
});
