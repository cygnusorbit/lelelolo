// Pure helpers for the route-eta function (no network), so they can be tested. The decoder for the line is in packages/types (roadRoute.ts).
export type RouteBody = { ok: true; orderId: string; lat: number; lng: number } | { ok: false; error: string };
export type RoadRoute = { polyline: string; distanceM: number; seconds: number };

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const inRange = (n: unknown, max: number): n is number => typeof n === 'number' && Number.isFinite(n) && Math.abs(n) <= max;

/** Body: { orderId, lat, lng } where lat/lng is the Customer's own position (sent only to ask for the route, never stored). */
export const parseRouteBody = (body: unknown): RouteBody => {
  const b = body as { orderId?: unknown; lat?: unknown; lng?: unknown } | null;
  if (typeof b?.orderId !== 'string' || !UUID.test(b.orderId)) return { ok: false, error: 'orderId must be an order id' };
  if (!inRange(b.lat, 90) || !inRange(b.lng, 180)) return { ok: false, error: 'lat and lng must be a real place' };
  return { ok: true, orderId: b.orderId, lat: b.lat, lng: b.lng };
};

export const ROUTES_FIELD_MASK = 'routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline';

/** Traffic-unaware is the cheapest Routes API level; the route is for the Vendor travelling to the Customer. */
export const routesRequestBody = (from: { lat: number; lng: number }, to: { lat: number; lng: number }) => ({
  origin: { location: { latLng: { latitude: from.lat, longitude: from.lng } } },
  destination: { location: { latLng: { latitude: to.lat, longitude: to.lng } } },
  travelMode: 'DRIVE',
  routingPreference: 'TRAFFIC_UNAWARE',
});

/** Reads Google's answer: duration arrives as text such as "754s". Returns null for anything unexpected. */
export const parseRoutesResponse = (data: unknown): RoadRoute | null => {
  const r = (data as { routes?: { duration?: unknown; distanceMeters?: unknown; polyline?: { encodedPolyline?: unknown } }[] } | null)?.routes?.[0];
  if (!r) return null;
  const seconds = typeof r.duration === 'string' ? Number.parseInt(r.duration.replace(/s$/, ''), 10) : Number.NaN;
  const poly = r.polyline?.encodedPolyline;
  if (!Number.isFinite(seconds) || typeof r.distanceMeters !== 'number' || typeof poly !== 'string' || poly === '') return null;
  return { polyline: poly, distanceM: r.distanceMeters, seconds };
};
