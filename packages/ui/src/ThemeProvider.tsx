import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AppState } from 'react-native';
import { applyPalette, type Palette } from '@lelelolo/tokens';

export type ThemeStorage = { getItem: (key: string) => Promise<string | null>; setItem: (key: string, value: string) => Promise<void> };
export type LoadPalette = () => Promise<Palette | null>;

const STORAGE_KEY = 'lelelolo.palette.v1';
/** How long the first start waits for the server's colours before drawing with the saved (or default) ones. */
export const FIRST_FETCH_WAIT_MS = 1500;

/**
 * Puts the admin's colours in place before the first screen draws: first the copy saved on the phone, then the server's
 * (waiting at most FIRST_FETCH_WAIT_MS). A change found later, when the app comes back to the front, is saved and shows at the
 * next start, so colours never change under the user's finger and the navigation state is never reset.
 * The theme is decoration: if storage or the network fails, the screens draw with the last good (or default) colours.
 */
export const ThemeProvider = ({ storage, load, children }: { storage: ThemeStorage; load: LoadPalette | null; children: ReactNode }) => {
  const [ready, setReady] = useState(false);
  const loadRef = useRef(load);
  loadRef.current = load;

  useEffect(() => {
    let alive = true;
    const fetchAndSave = async (): Promise<Palette | null> => {
      const current = loadRef.current;
      if (!current) return null;
      try {
        const palette = await current();
        if (palette) await storage.setItem(STORAGE_KEY, JSON.stringify(palette));
        return palette;
      } catch {
        return null; // offline or server error: keep the saved colours
      }
    };
    const start = async () => {
      try {
        const saved = await storage.getItem(STORAGE_KEY);
        if (saved) applyPalette(JSON.parse(saved));
      } catch {
        // a damaged saved copy is ignored; the defaults stay
      }
      let timer: ReturnType<typeof setTimeout> | undefined;
      const timeout = new Promise<null>((resolve) => { timer = setTimeout(() => resolve(null), FIRST_FETCH_WAIT_MS); });
      const fresh = await Promise.race([fetchAndSave(), timeout]);
      if (timer) clearTimeout(timer);
      if (fresh && alive) applyPalette(fresh);
      if (alive) setReady(true);
    };
    void start();
    const sub = AppState.addEventListener('change', (state) => { if (state === 'active') void fetchAndSave(); });
    return () => { alive = false; sub.remove(); };
  }, [storage]);

  return ready ? <>{children}</> : null;
};
