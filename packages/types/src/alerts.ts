import { z } from 'zod';

/** Which kinds of news a follower wants about one favourite shop. */
export type FavouriteAlerts = { online: boolean; offer: boolean; coupon: boolean };
export const noFavouriteAlerts: FavouriteAlerts = { online: false, offer: false, coupon: false };
export const FavouriteRowSchema = z.object({ vendor_id: z.string().uuid(), notify: z.boolean(), notify_offer: z.boolean(), notify_coupon: z.boolean() });
export type FavouriteView = { vendorId: string; notify: boolean; alerts: FavouriteAlerts };
export const toFavouriteView = (r: z.infer<typeof FavouriteRowSchema>): FavouriteView => ({
  vendorId: r.vendor_id, notify: r.notify, alerts: { online: r.notify, offer: r.notify_offer, coupon: r.notify_coupon },
});

/** "Tell me when a new <category> opens within <radius> of <saved place>". */
export const PlaceAlertRowSchema = z.object({ id: z.string().uuid(), place_id: z.string().uuid(), category_id: z.string().uuid(), radius_m: z.number().int() });
export type PlaceAlert = { id: string; placeId: string; categoryId: string; radiusM: number };
export const toPlaceAlert = (r: z.infer<typeof PlaceAlertRowSchema>): PlaceAlert => ({ id: r.id, placeId: r.place_id, categoryId: r.category_id, radiusM: r.radius_m });

/** The distances a person can choose for a place alert, in metres (the database accepts 500 to 20000). */
export const placeAlertRadii: readonly number[] = [1000, 3000, 5000, 10000];
export const DEFAULT_ALERT_RADIUS_M = 3000;

/** Does this person have an alert for that place and category? */
export const alertFor = (alerts: readonly PlaceAlert[], placeId: string, categoryId: string): PlaceAlert | undefined =>
  alerts.find((a) => a.placeId === placeId && a.categoryId === categoryId);
/** The distance already chosen for a place (its first alert), else the default. */
export const radiusFor = (alerts: readonly PlaceAlert[], placeId: string): number => alerts.find((a) => a.placeId === placeId)?.radiusM ?? DEFAULT_ALERT_RADIUS_M;
