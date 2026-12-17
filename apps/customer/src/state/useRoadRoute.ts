import { useEffect, useRef, useState } from 'react';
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
