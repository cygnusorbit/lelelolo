import { isLanguageCode, isLocale, type Locale } from './locale';

/** The part of AsyncStorage this package uses. The apps pass the real one; tests pass a stand-in. */
export type KeyValueStorage = { getItem: (key: string) => Promise<string | null>; setItem: (key: string, value: string) => Promise<unknown> };

export const LOCALE_KEY = 'lelelolo.locale';
/** The phone's language the last time the app started, to notice a change made in the phone's own Settings. */
export const PHONE_LOCALE_KEY = 'lelelolo.phoneLocale';
/** Set only when the person picks a language in the app, so a language that was filled in automatically can still follow the Country. */
export const LOCALE_CHOSEN_KEY = 'lelelolo.localeChosen';

export const loadLocaleChosen = async (storage: KeyValueStorage): Promise<boolean> => {
  try { return (await storage.getItem(LOCALE_CHOSEN_KEY)) === '1'; } catch { return false; }
};

export const saveLocaleChosen = async (storage: KeyValueStorage): Promise<void> => {
  try { await storage.setItem(LOCALE_CHOSEN_KEY, '1'); } catch { /* the choice still stands for this session */ }
};

/** The language the person chose last time, or null when they never chose or storage failed. */
export const loadSavedLocale = async (storage: KeyValueStorage): Promise<Locale | null> => {
  try {
    const saved = await storage.getItem(LOCALE_KEY);
    return isLocale(saved) ? saved : null;
  } catch { return null; }
};

/** Remembers the choice. A failure only means it is not remembered next time. */
export const loadPhoneLocale = async (storage: KeyValueStorage): Promise<Locale | null> => {
  try {
    const saved = await storage.getItem(PHONE_LOCALE_KEY);
    return isLocale(saved) ? saved : null;
  } catch { return null; }
};

export const savePhoneLocale = async (storage: KeyValueStorage, locale: Locale): Promise<void> => {
  try { await storage.setItem(PHONE_LOCALE_KEY, locale); } catch { /* checked again next start */ }
};

/** The language the person chose last time (any language code), or null when they never chose or storage failed. */
export const loadSavedLanguage = async (storage: KeyValueStorage): Promise<string | null> => {
  try {
    const saved = await storage.getItem(LOCALE_KEY);
    return isLanguageCode(saved) ? saved : null;
  } catch { return null; }
};

export const saveLocale = async (storage: KeyValueStorage, locale: string): Promise<void> => {
  try { await storage.setItem(LOCALE_KEY, locale); } catch { /* not remembered this time */ }
};
