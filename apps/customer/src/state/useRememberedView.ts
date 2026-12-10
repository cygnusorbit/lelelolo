import AsyncStorage from '@react-native-async-storage/async-storage';
import { useCallback, useEffect, useState } from 'react';

export type ViewMode = 'map' | 'grid';
const KEY = 'lookaround.view';

/** Map or Grid; the last choice is remembered (design: Look Around). */
export const useRememberedView = (): [ViewMode, (m: ViewMode) => void] => {
  const [mode, setMode] = useState<ViewMode>('map');

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((saved) => { if (saved === 'map' || saved === 'grid') setMode(saved); })
      .catch(() => { /* storage unavailable: stay on the default */ });
  }, []);

  const update = useCallback((next: ViewMode) => {
    setMode(next);
    AsyncStorage.setItem(KEY, next).catch(() => { /* not remembered this time */ });
  }, []);

  return [mode, update];
};
