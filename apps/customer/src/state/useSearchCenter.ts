import * as Location from 'expo-location';
import { useCallback, useEffect, useState } from 'react';
import type { GeoPoint } from '@lelelolo/types';
import { DEFAULT_CENTER } from '../data/seed';

export type CenterSource = 'gps' | 'default' | 'denied';

/** GPS when permitted, otherwise a default place. The searcher's location is kept in memory. Searching never sends it; the one exception is a rounded copy sent once per sign-in to pick the franchise (useRouteByPosition), which the server does not store. */
export const useSearchCenter = () => {
  const [center, setCenter] = useState<GeoPoint>(DEFAULT_CENTER);
  const [source, setSource] = useState<CenterSource>('default');

  const locate = useCallback(async () => {
    const perm = await Location.requestForegroundPermissionsAsync();
    if (perm.status !== 'granted') { setSource('denied'); return; }
    const pos = await Location.getCurrentPositionAsync({});
    setCenter({ lat: pos.coords.latitude, lng: pos.coords.longitude });
    setSource('gps');
  }, []);

  useEffect(() => { locate().catch(() => setSource('denied')); }, [locate]);

  return { center, source, setCenter, locate };
};
