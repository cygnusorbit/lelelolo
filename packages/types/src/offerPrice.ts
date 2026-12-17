import { translate } from '@lelelolo/i18n';
import { todayInZone } from './dateRange';

/** What a Customer pays for one unit and what to show: the Normal price, the Discount price while it is live, and the percent saved. */
export type OfferPrice = { normalMinor: number; payMinor: number; discounted: boolean; percent: number | null };

/** A discount is live until the end of its last day (the Country's / territory's time zone), the same rule the database applies when it charges. */
export const offerPrice = (normalMinor: number, discountMinor: number | null | undefined, endsOn: string | null | undefined, today: string = todayInZone()): OfferPrice => {
  const live = discountMinor !== null && discountMinor !== undefined && discountMinor < normalMinor && (endsOn === null || endsOn === undefined || endsOn >= today);
  if (!live) return { normalMinor, payMinor: normalMinor, discounted: false, percent: null };
  return { normalMinor, payMinor: discountMinor, discounted: true, percent: normalMinor > 0 ? Math.round(((normalMinor - discountMinor) * 100) / normalMinor) : null };
};

/** Entered by a Vendor: the Discount price must be below the Normal price. Empty (null) is fine. */
export const discountProblem = (normalMinor: number, discountMinor: number | null): string | null =>
  discountMinor !== null && discountMinor >= normalMinor ? translate('field.err.discount') : null;
