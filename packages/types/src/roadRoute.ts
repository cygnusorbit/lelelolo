import { z } from 'zod';
import { distanceMeters } from './privacy';
import type { GeoPoint } from './domain';

/** The answer of the route-eta function: Google's encoded line, the road distance and the time in seconds. */
export const RoadRouteSchema = z.object({ polyline: z.string().min(1), distanceM: z.number().nonnegative(), seconds: z.number().nonnegative() });
export type RoadRoute = z.infer<typeof RoadRouteSchema>;

/** Google's encoded polyline (precision 5) turned into points. Returns the points read so far if the text is cut short. */
export const decodePolyline = (encoded: string): GeoPoint[] => {
  const points: GeoPoint[] = [];
  let index = 0;
  let lat = 0;
  let lng = 0;
  const readValue = (): number | null => {
    let result = 0;
    let shift = 0;
    for (;;) {
      if (index >= encoded.length) return null;
      const b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
      if (b < 0x20) break;
    }
    return result & 1 ? ~(result >> 1) : result >> 1;
  };
  while (index < encoded.length) {
    const dLat = readValue();
    const dLng = readValue();
    if (dLat === null || dLng === null) break;
    lat += dLat;
    lng += dLng;
    points.push({ lat: lat / 1e5, lng: lng / 1e5 });
  }
  return points;
};

/** Whole minutes, at least 1. */
export const roadMinutes = (seconds: number): number => Math.max(1, Math.ceil(seconds / 60));

/** A new road route costs a request, so the app asks again only when the Vendor moved this far, or this long passed, and never twice within the gap. */
export const ROUTE_MIN_GAP_MS = 30_000;
export const ROUTE_REFRESH_MS = 60_000;
export const ROUTE_REFRESH_METERS = 200;
export type RouteAsk = { atMs: number; from: GeoPoint };

export const shouldRefreshRoute = (last: RouteAsk | null, nowMs: number, vendor: GeoPoint): boolean => {
  if (last === null) return true;
  const gap = nowMs - last.atMs;
  if (gap < ROUTE_MIN_GAP_MS) return false;
  return gap >= ROUTE_REFRESH_MS || distanceMeters(last.from, vendor) >= ROUTE_REFRESH_METERS;
};
