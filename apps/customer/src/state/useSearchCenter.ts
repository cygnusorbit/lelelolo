import * as Location from 'expo-location';
import { useCallback, useEffect, useState } from 'react';
import { distanceMeters, type GeoPoint } from '@lelelolo/types';
import { DEFAULT_CENTER } from '../data/seed';
import { useCountry } from './country';

export type CenterSource = 'gps' | 'default' | 'denied';
/** Farther than this from the Country picked on the Country button, the phone is somewhere else: the picked Country is shown. */
const SAME_AREA_M = 300_000;

/** GPS when permitted, otherwise a default place. The searcher's location is kept in memory. Searching never sends it; the one exception is a rounded copy sent once per sign-in to pick the franchise (useRouteByPosition), which the server does not store. */
export const useSearchCenter = () => {
  const { current, pickedCenter } = useCountry();
  const [gps, setGps] = useState<GeoPoint | null>(null);
  const [source, setSource] = useState<CenterSource>('default');

  const locate = useCallback(async () => {
    const perm = await Location.requestForegroundPermissionsAsync();
    if (perm.status !== 'granted') { setSource('denied'); return; }
    const pos = await Location.getCurrentPositionAsync({});
    setGps({ lat: pos.coords.latitude, lng: pos.coords.longitude });
    setSource('gps');
  }, []);

  useEffect(() => { locate().catch(() => setSource('denied')); }, [locate]);

  // Someone who picked another Country looks around there. Its middle is not their position, so it is never used (or sent) as one.
  if (gps && !(pickedCenter && distanceMeters(gps, pickedCenter) > SAME_AREA_M)) return { center: gps, source, locate };
  return { center: pickedCenter ?? current?.center ?? DEFAULT_CENTER, source: source === 'gps' || pickedCenter ? 'default' as const : source, locate };
};
