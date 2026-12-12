import { useEffect, useRef } from 'react';
import type { GeoPoint } from '@lelelolo/types';
import { useApis } from './session';
import type { CenterSource } from './useSearchCenter';

/**
 * Once per sign-in, tells the server roughly where the phone is (rounded to about a kilometre, never stored) so the customer is placed in the
 * franchise that covers that area. The server leaves them alone while they have an active order or open request, or when they are outside every
 * area. A change shows in the app colours and brand after the next app start. Failures are ignored: the customer simply stays where they are.
 */
export const useRouteByPosition = (signedIn: boolean, source: CenterSource, center: GeoPoint): void => {
  const apis = useApis();
  const done = useRef(false);
  useEffect(() => {
    if (!signedIn) { done.current = false; return; }
    if (!apis || source !== 'gps' || done.current) return;
    done.current = true;
    void apis.account.routeMe(center);
  }, [signedIn, apis, source, center]);
};
