import { translate } from '@lelelolo/i18n';
import { getCountrySettings } from './countrySettings';

/** Average speed used for arrival estimates in city traffic. Replaced by a routes service in a later release. */
export const TRAVEL_SPEED_KMH = 25;
/** A location older than this is shown as "last seen" instead of live. */
export const LOCATION_STALE_MS = 60_000;

/** Whole minutes, at least 1, at the average city speed. */
export const etaMinutes = (meters: number, speedKmh: number = TRAVEL_SPEED_KMH): number =>
  Math.max(1, Math.ceil(meters / ((speedKmh * 1000) / 60)));

export const formatDistance = (meters: number): string => {
  if (getCountrySettings()?.distanceUnit === 'mi') return translate('unit.miles', { n: Math.max(0.1, meters / 1609.344).toFixed(1) });
  return meters < 1000 ? translate('unit.meters', { n: Math.max(10, Math.round(meters / 10) * 10) }) : translate('unit.km', { n: (meters / 1000).toFixed(1) });
};

export type Freshness = 'live' | 'stale';
export const locationFreshness = (updatedAtMs: number, nowMs: number): Freshness => (nowMs - updatedAtMs > LOCATION_STALE_MS ? 'stale' : 'live');

export const formatAge = (updatedAtMs: number, nowMs: number): string => {
  const s = Math.max(0, Math.round((nowMs - updatedAtMs) / 1000));
  return s < 60 ? translate('time.secondsAgo', { n: s }) : translate('time.minutesAgo', { n: Math.floor(s / 60) });
};
