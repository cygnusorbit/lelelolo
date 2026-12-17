"""Patch 271 (Road route, phase 2): the app side. Decoder and refresh rule in packages/types, the route-eta call in the tracking api, a hook, the road line on TrackingMap, road distance and minutes on TrackingCard, and the texts.
Plan lines: MASTER_PLAN 306 (Routes API for arrival times), 202 (live arrival time), 442 (road route not built). Pattern: createTranslateApi (functions.invoke, bonus feature that falls back quietly), TrackingMap/TrackingCard as they are."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("271_road_route_app")

p.create("packages/types/src/roadRoute.ts", r"""import { z } from 'zod';
import { distanceMeters } from './geo';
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
""")
p.create("packages/types/src/roadRoute.test.ts", r"""import { describe, expect, it } from 'vitest';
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
""")
p.replace_once("packages/types/src/index.ts", "export * from './tracking';", "export * from './tracking';\nexport * from './roadRoute';")

T = "packages/supabase/src/tracking.ts"
p.replace_once(T, "import { translate } from '@lelelolo/i18n';", "import { translate } from '@lelelolo/i18n';\nimport { RoadRouteSchema, type GeoPoint, type RoadRoute } from '@lelelolo/types';")
p.replace_once(T, "  subscribe(orderId: string,", """  /** The road route from the Vendor to the Customer's own position (sent only to ask, never stored). Null when it is not available: switched off, no key, limit reached or no answer. The order page then keeps the straight line. */
  async roadRoute(orderId: string, mine: GeoPoint): Promise<ApiResult<RoadRoute | null>> {
    const { data, error } = await client.functions.invoke('route-eta', { body: { orderId, lat: mine.lat, lng: mine.lng } });
    if (error) return ok(null);
    const parsed = RoadRouteSchema.safeParse(data);
    return ok(parsed.success ? parsed.data : null);
  },

  subscribe(orderId: string,""")

p.create("apps/customer/src/state/useRoadRoute.ts", r"""import { useEffect, useRef, useState } from 'react';
import { decodePolyline, shouldRefreshRoute, type GeoPoint, type RouteAsk } from '@lelelolo/types';
import { useApis } from './session';

export type RoadRouteView = { points: GeoPoint[]; distanceM: number; seconds: number };

/** The road route while the Vendor is On my way. Asks the route-eta function when the Vendor has moved or a minute has passed (see shouldRefreshRoute); null until an answer comes, and always null when the service is off, so the screen keeps the straight line. */
export const useRoadRoute = (orderId: string, active: boolean, vendor: GeoPoint | null, mine: GeoPoint | null): RoadRouteView | null => {
  const apis = useApis();
  const [route, setRoute] = useState<RoadRouteView | null>(null);
  const last = useRef<RouteAsk | null>(null);
  const busy = useRef(false);

  useEffect(() => {
    if (active) return;
    last.current = null;
    setRoute(null);
  }, [active]);

  const vendorLat = vendor?.lat;
  const vendorLng = vendor?.lng;
  useEffect(() => {
    if (!apis || !active || vendorLat === undefined || vendorLng === undefined || !mine || busy.current) return;
    const from = { lat: vendorLat, lng: vendorLng };
    const now = Date.now();
    if (!shouldRefreshRoute(last.current, now, from)) return;
    busy.current = true;
    last.current = { atMs: now, from };
    void apis.tracking.roadRoute(orderId, mine)
      .then((r) => {
        if (!r.ok || r.data === null) return;
        const points = decodePolyline(r.data.polyline);
        if (points.length >= 2) setRoute({ points, distanceM: r.data.distanceM, seconds: r.data.seconds });
      })
      .finally(() => { busy.current = false; });
  }, [apis, orderId, active, vendorLat, vendorLng, mine?.lat, mine?.lng]);

  return route;
};
""")

M = "apps/customer/src/components/TrackingMap.tsx"
p.replace_once(M, "/** The vendor's live pin and the customer's own position, joined by a straight line (not a road route). The map follows the vendor as the pin moves. */\nexport const TrackingMap = ({ vendor, mine }: { vendor: GeoPoint; mine: GeoPoint }) => {",
 "/** The vendor's live pin and the customer's own position, joined by the road route when there is one, else by a straight line. The map follows the vendor as the pin moves. */\nexport const TrackingMap = ({ vendor, mine, road }: { vendor: GeoPoint; mine: GeoPoint; road?: readonly GeoPoint[] | null }) => {")
p.replace_once(M, "<Polyline coordinates={[{ latitude: vendor.lat, longitude: vendor.lng }, { latitude: mine.lat, longitude: mine.lng }]}",
 "<Polyline coordinates={road ? road.map((q) => ({ latitude: q.lat, longitude: q.lng })) : [{ latitude: vendor.lat, longitude: vendor.lng }, { latitude: mine.lat, longitude: mine.lng }]}")

V = "packages/ui/src/TrackingViews.tsx"
p.replace_once(V, "import { etaMinutes, formatAge, formatDistance, locationFreshness } from '@lelelolo/types';", "import { etaMinutes, formatAge, formatDistance, locationFreshness, roadMinutes } from '@lelelolo/types';")
p.replace_once(V, "  nowMs: number;\n};", "  nowMs: number;\n  /** The road distance and time when a road route is known; the straight-line estimate is used when it is not. */\n  road?: { distanceM: number; seconds: number } | null;\n};")
p.replace_once(V, "export const TrackingCard = ({ distanceM, updatedAtMs, nowMs }: TrackingCardProps) => {", "export const TrackingCard = ({ distanceM, updatedAtMs, nowMs, road }: TrackingCardProps) => {")
p.replace_once(V, "translate('track.awayEta', { distance: formatDistance(distanceM), minutes: etaMinutes(distanceM) })", "road ? translate('track.awayEta', { distance: formatDistance(road.distanceM), minutes: roadMinutes(road.seconds) }) : translate('track.awayEta', { distance: formatDistance(distanceM), minutes: etaMinutes(distanceM) })")
p.replace_once(V, "<Text style={{ ...nativeText.caption }}>{translate('track.estimate')}</Text>", "<Text style={{ ...nativeText.caption }}>{translate(road ? 'track.estimateRoad' : 'track.estimate')}</Text>")

p.replace_once("packages/i18n/src/messages/en.ts", "  'track.estimate': 'The estimate is a straight line at city speed, not a route.',", "  'track.estimate': 'The estimate is a straight line at city speed, not a route.',\n  'track.estimateRoad': 'The arrival time follows the roads and can change with traffic.',")
p.replace_once("packages/i18n/src/messages/th.ts", "  'track.estimate': 'เวลาโดยประมาณคิดจากเส้นตรงด้วยความเร็วในเมือง ไม่ใช่เส้นทางจริง',", "  'track.estimate': 'เวลาโดยประมาณคิดจากเส้นตรงด้วยความเร็วในเมือง ไม่ใช่เส้นทางจริง',\n  'track.estimateRoad': 'เวลาที่จะถึงคิดตามเส้นทางถนนจริง และอาจเปลี่ยนไปตามการจราจร',")

O = "apps/customer/app/orders/[id].tsx"
p.replace_once(O, "import { currentPosition } from '../../src/state/device';", "import { currentPosition } from '../../src/state/device';\nimport { useRoadRoute } from '../../src/state/useRoadRoute';")
p.replace_once(O, "  const [nowMs, setNowMs] = useState(() => Date.now());\n", "  const [nowMs, setNowMs] = useState(() => Date.now());\n  const road = useRoadRoute(id, onTheWay, vendorLocation, mine);\n")
p.replace_once(O, "// My own position is read once while the vendor is on the way, only to work out the distance. It is never sent or stored.", "// My own position is read once while the vendor is on the way, to work out the distance. It is sent only to ask for the road route (when the Master has switched that on), and never stored.")
p.replace_once(O, "<TrackingMap vendor={vendorLocation} mine={mine} />", "<TrackingMap vendor={vendorLocation} mine={mine} road={road?.points ?? null} />")
p.replace_once(O, "updatedAtMs={vendorLocation?.updatedAtMs ?? null} nowMs={nowMs} />", "updatedAtMs={vendorLocation?.updatedAtMs ?? null} nowMs={nowMs} road={road} />")
p.apply()
