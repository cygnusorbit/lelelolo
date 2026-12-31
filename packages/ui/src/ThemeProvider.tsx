import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AppState } from 'react-native';
import { applyLook, applyPalette, applyTypography, parseTypography, type Look, type Palette, type Typography } from '@lelelolo/tokens';
import { loadFontFamily } from './fontFiles';
import { capPhoneTextScaling } from './phoneTextCap';

export type ThemeStorage = { getItem: (key: string) => Promise<string | null>; setItem: (key: string, value: string) => Promise<void> };
export type LoadPalette = () => Promise<Palette | null>;
export type LoadTypography = () => Promise<Typography | null>;
export type LoadLook = () => Promise<Look | null>;

const STORAGE_KEY = 'lelelolo.palette.v1';
const TYPOGRAPHY_KEY = 'lelelolo.typography.v1';
const LOOK_KEY = 'lelelolo.look.v1';
/** How long the first start waits for the server's colours and text settings before drawing with the saved (or default) ones. */
export const FIRST_FETCH_WAIT_MS = 1500;
/** How long a chosen font may take to get ready before the phone's own font is used instead. */
export const FONT_WAIT_MS = 1500;

const within = async <T,>(work: Promise<T>, ms: number, fallback: T): Promise<T> => {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<T>((resolve) => { timer = setTimeout(() => resolve(fallback), ms); });
  const result = await Promise.race([work, timeout]);
  if (timer) clearTimeout(timer);
  return result;
};

/** Puts the text settings in place. A font that cannot get ready in time is replaced by the phone's own font, so text is never missing or invisible. */
const applyText = async (text: Typography): Promise<void> => {
  const fontReady = text.family === 'system' ? true : await within(loadFontFamily(text.family), FONT_WAIT_MS, false);
  applyTypography(fontReady ? text : { ...text, family: 'system' });
  capPhoneTextScaling();
};

/**
 * Puts the admin's colours, look (corners, shadow, spacing, icons) and text settings (size, weight, font) in place before the first screen draws: first the copies saved on the phone,
 * then the server's (waiting at most FIRST_FETCH_WAIT_MS). A change found later, when the app comes back to the front, is saved and shows at the
 * next start, so looks never change under the user's finger and the navigation state is never reset.
 * The theme is decoration: if storage, the network or a font file fails, the screens draw with the last good (or default) look.
 */
export const ThemeProvider = ({ storage, load, loadTypography = null, loadLook = null, children }: { storage: ThemeStorage; load: LoadPalette | null; loadTypography?: LoadTypography | null; loadLook?: LoadLook | null; children: ReactNode }) => {
  const [ready, setReady] = useState(false);
  const loadRef = useRef(load);
  loadRef.current = load;
  const loadTypographyRef = useRef(loadTypography);
  loadTypographyRef.current = loadTypography;
  const loadLookRef = useRef(loadLook);
  loadLookRef.current = loadLook;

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
    const fetchAndSaveText = async (): Promise<Typography | null> => {
      const current = loadTypographyRef.current;
      if (!current) return null;
      try {
        const text = await current();
        if (text) await storage.setItem(TYPOGRAPHY_KEY, JSON.stringify(text));
        return text;
      } catch {
        return null; // offline or server error: keep the saved text settings
      }
    };
    const fetchAndSaveLook = async (): Promise<Look | null> => {
      const current = loadLookRef.current;
      if (!current) return null;
      try {
        const look = await current();
        if (look) await storage.setItem(LOOK_KEY, JSON.stringify(look));
        return look;
      } catch {
        return null; // offline or server error: keep the saved look
      }
    };
    const start = async () => {
      try {
        const saved = await storage.getItem(STORAGE_KEY);
        if (saved) applyPalette(JSON.parse(saved));
      } catch {
        // a damaged saved copy is ignored; the defaults stay
      }
      try {
        const savedLook = await storage.getItem(LOOK_KEY);
        if (savedLook) applyLook(JSON.parse(savedLook));
      } catch {
        // a damaged saved copy is ignored; the standard look stays
      }
      try {
        const savedText = parseTypography(JSON.parse((await storage.getItem(TYPOGRAPHY_KEY)) ?? 'null'));
        if (savedText) await applyText(savedText);
      } catch {
        // a damaged saved copy is ignored; the standard text stays
      }
      capPhoneTextScaling(); // also when no text settings were saved or fetched: the standard 100 percent still gets the cap
      const [fresh, freshText, freshLook] = await within(Promise.all([fetchAndSave(), fetchAndSaveText(), fetchAndSaveLook()]), FIRST_FETCH_WAIT_MS, [null, null, null] as [Palette | null, Typography | null, Look | null]);
      if (fresh && alive) applyPalette(fresh);
      if (freshLook && alive) applyLook(freshLook);
      if (freshText && alive) await applyText(freshText);
      if (alive) setReady(true);
    };
    void start();
    const sub = AppState.addEventListener('change', (state) => { if (state === 'active') { void fetchAndSave(); void fetchAndSaveText(); void fetchAndSaveLook(); } });
    return () => { alive = false; sub.remove(); };
  }, [storage]);

  return ready ? <>{children}</> : null;
};
