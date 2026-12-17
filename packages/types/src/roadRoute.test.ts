import { describe, expect, it } from 'vitest';
import { ROUTE_MIN_GAP_MS, ROUTE_REFRESH_MS, RoadRouteSchema, decodePolyline, roadMinutes, shouldRefreshRoute } from './roadRoute';

describe('road route', () => {
  it("decodes Google's example line", () => {
    const pts = decodePolyline('_p~iF~ps|U_ulLnnqC_mqNvxq`@');
    expect(pts).toEqual([{ lat: 38.5, lng: -120.2 }, { lat: 40.7, lng: -120.95 }, { lat: 43.252, lng: -126.453 }]);
  });
  it('gives what it could read from a cut line and nothing from an empty one', () => {
    expect(decodePolyline('_p~iF~ps|U_ulL')).toEqual([{ lat: 38.5, lng: -120.2 }]);
    expect(decodePolyline('')).toEqual([]);
  });
  it('rounds the road time up to whole minutes, at least 1', () => {
    expect(roadMinutes(0)).toBe(1);
    expect(roadMinutes(61)).toBe(2);
    expect(roadMinutes(754)).toBe(13);
  });
  it('reads the function answer and refuses a broken one', () => {
    expect(RoadRouteSchema.safeParse({ polyline: 'abc', distanceM: 5000, seconds: 700 }).success).toBe(true);
    expect(RoadRouteSchema.safeParse({ polyline: '', distanceM: 5000, seconds: 700 }).success).toBe(false);
    expect(RoadRouteSchema.safeParse({ polyline: 'abc', distanceM: -1, seconds: 700 }).success).toBe(false);
  });
  it('asks at once the first time, then only after the gap and when the Vendor moved or a minute passed', () => {
    const here = { lat: 13.75, lng: 100.5 };
    const far = { lat: 13.755, lng: 100.5 }; // about 555 m
    const near = { lat: 13.7505, lng: 100.5 }; // about 55 m
    const last = { atMs: 1_000_000, from: here };
    expect(shouldRefreshRoute(null, 0, here)).toBe(true);
    expect(shouldRefreshRoute(last, last.atMs + ROUTE_MIN_GAP_MS - 1, far)).toBe(false);
    expect(shouldRefreshRoute(last, last.atMs + ROUTE_MIN_GAP_MS, far)).toBe(true);
    expect(shouldRefreshRoute(last, last.atMs + ROUTE_MIN_GAP_MS, near)).toBe(false);
    expect(shouldRefreshRoute(last, last.atMs + ROUTE_REFRESH_MS, near)).toBe(true);
  });
});
