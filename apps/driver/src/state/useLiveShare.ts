import * as Location from 'expo-location';
import { useEffect, useState } from 'react';
import { useApis } from './AuthProvider';

const SHARE_EVERY_MS = 10_000;

export type ShareState = 'off' | 'starting' | 'sharing' | 'denied' | 'failed';

/**
 * Shares this phone's position with the customer while `active` (the order is "on the way"), and stops the moment it is not.
 * Foreground only: it works while the app is open. The database also refuses and deletes the position after arrival.
 */
export const useLiveShare = (orderId: string, active: boolean): ShareState => {
  const apis = useApis();
  const [state, setState] = useState<ShareState>('off');
  useEffect(() => {
    if (!active || !apis) { setState('off'); return undefined; }
    let alive = true;
    let sub: Location.LocationSubscription | null = null;
    setState('starting');
    void (async () => {
      const perm = await Location.requestForegroundPermissionsAsync();
      if (!alive) return;
      if (perm.status !== 'granted') { setState('denied'); return; }
      const s = await Location.watchPositionAsync({ accuracy: Location.Accuracy.Balanced, timeInterval: SHARE_EVERY_MS, distanceInterval: 0 }, (pos) => {
        void apis.tracking.pushLocation(orderId, pos.coords.latitude, pos.coords.longitude).then((r) => { if (alive) setState(r.ok ? 'sharing' : 'failed'); });
      });
      if (alive) sub = s; else s.remove();
    })().catch(() => { if (alive) setState('failed'); });
    return () => { alive = false; sub?.remove(); };
  }, [apis, orderId, active]);
  return state;
};
