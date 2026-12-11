import { isLocale, type Locale } from './locale';

/** The part of AsyncStorage this package uses. The apps pass the real one; tests pass a stand-in. */
export type KeyValueStorage = { getItem: (key: string) => Promise<string | null>; setItem: (key: string, value: string) => Promise<unknown> };

export const LOCALE_KEY = 'lelelolo.locale';

/** The language the person chose last time, or null when they never chose or storage failed. */
export const loadSavedLocale = async (storage: KeyValueStorage): Promise<Locale | null> => {
  try {
    const saved = await storage.getItem(LOCALE_KEY);
    return isLocale(saved) ? saved : null;
  } catch { return null; }
};

/** Remembers the choice. A failure only means it is not remembered next time. */
export const saveLocale = async (storage: KeyValueStorage, locale: Locale): Promise<void> => {
  try { await storage.setItem(LOCALE_KEY, locale); } catch { /* not remembered this time */ }
};
