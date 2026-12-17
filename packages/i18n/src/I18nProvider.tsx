import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { setActiveTranslator } from './active';
import { mayApplyCountryDefault, phoneLocale, resolveLocale, type Locale } from './locale';
import { loadLocaleChosen, loadPhoneLocale, loadSavedLocale, saveLocale, saveLocaleChosen, savePhoneLocale, type KeyValueStorage } from './storage';
import { createTranslator, type Translate } from './translator';

type I18nValue = { locale: Locale; t: Translate; setLocale: (next: Locale) => void; applyCountryDefault: (next: Locale) => Promise<void> };

const english = createTranslator('en');
const I18nContext = createContext<I18nValue>({ locale: 'en', t: english, setLocale: () => undefined, applyCountryDefault: async () => undefined });

/**
 * Put once at the very top of each app. The language is the phone's own language when that changed since the last start (the person picked it in the phone's Settings),
 * otherwise the one the person chose last time, otherwise the phone's own language.
 * Pass `initialLocale` only in tests.
 */
export const I18nProvider = ({ storage, initialLocale, children }: { storage: KeyValueStorage; initialLocale?: Locale; children: ReactNode }) => {
  const [locale, setLocaleState] = useState<Locale>(initialLocale ?? phoneLocale());
  const startup = useRef<Promise<{ chosen: boolean; phoneChanged: boolean }>>(Promise.resolve({ chosen: true, phoneChanged: false }));
  const picked = useRef(false);

  useEffect(() => {
    let cancelled = false;
    const phone = phoneLocale();
    startup.current = Promise.all([loadLocaleChosen(storage), loadPhoneLocale(storage)]).then(([chosen, lastPhone]) => ({ chosen, phoneChanged: lastPhone !== null && lastPhone !== phone }));
    Promise.all([loadSavedLocale(storage), loadPhoneLocale(storage)]).then(([saved, lastPhone]) => {
      if (cancelled) return;
      const next = resolveLocale({ saved, lastPhone, phone });
      setLocaleState(next);
      if (next !== saved) void saveLocale(storage, next);
      if (lastPhone !== phone) void savePhoneLocale(storage, phone);
    });
    return () => { cancelled = true; };
  }, [storage]);

  const setLocale = useCallback((next: Locale) => { picked.current = true; setLocaleState(next); void saveLocale(storage, next); void saveLocaleChosen(storage); }, [storage]);
  /** The language of the person's Country. Does nothing once the person picked a language, or when the phone's own language setting just changed. */
  const applyCountryDefault = useCallback(async (next: Locale) => {
    const { chosen, phoneChanged } = await startup.current;
    if (picked.current || !mayApplyCountryDefault({ chosen, phoneChanged })) return;
    setLocaleState(next);
    void saveLocale(storage, next);
  }, [storage]);
  const value = useMemo<I18nValue>(() => {
    const t = createTranslator(locale);
    setActiveTranslator(locale, t); // before the screens below render, so shared code already speaks the new language
    return { locale, t, setLocale, applyCountryDefault };
  }, [locale, setLocale, applyCountryDefault]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};

/** `const t = useT(); t('orders.empty')`. Works without a provider (English), so shared components can be tested alone. */
export const useT = (): Translate => useContext(I18nContext).t;
export const useLocale = (): { locale: Locale; setLocale: (next: Locale) => void } => {
  const { locale, setLocale } = useContext(I18nContext);
  return { locale, setLocale };
};
/** For the one component that reads the Country's language from the server and offers it; screens use useLocale. */
export const useCountryLanguage = (): ((next: Locale) => Promise<void>) => useContext(I18nContext).applyCountryDefault;
