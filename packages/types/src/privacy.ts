import type { GeoPoint } from './domain';

/** Customer requests show a rounded area until accepted (anti-goal: no exact location without consent). */
export const roundForPrivacy = (p: GeoPoint, decimals = 2): GeoPoint => {
  const f = 10 ** decimals;
  return { lat: Math.round(p.lat * f) / f, lng: Math.round(p.lng * f) / f };
};

export const visibleCustomerLocation = (exact: GeoPoint, accepted: boolean): GeoPoint =>
  accepted ? exact : roundForPrivacy(exact);

const EARTH_RADIUS_M = 6_371_000;
export const distanceMeters = (a: GeoPoint, b: GeoPoint): number => {
  const rad = (d: number) => (d * Math.PI) / 180;
  const dLat = rad(b.lat - a.lat);
  const dLng = rad(b.lng - a.lng);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * EARTH_RADIUS_M * Math.asin(Math.sqrt(h));
};
