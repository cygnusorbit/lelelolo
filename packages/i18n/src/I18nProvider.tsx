import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { setActiveTranslator } from './active';
import { phoneLocale, resolveLocale, type Locale } from './locale';
import { loadPhoneLocale, loadSavedLocale, saveLocale, savePhoneLocale, type KeyValueStorage } from './storage';
import { createTranslator, type Translate } from './translator';

type I18nValue = { locale: Locale; t: Translate; setLocale: (next: Locale) => void };

const english = createTranslator('en');
const I18nContext = createContext<I18nValue>({ locale: 'en', t: english, setLocale: () => undefined });

/**
 * Put once at the very top of each app. The language is the phone's own language when that changed since the last start (the person picked it in the phone's Settings),
 * otherwise the one the person chose last time, otherwise the phone's own language.
 * Pass `initialLocale` only in tests.
 */
export const I18nProvider = ({ storage, initialLocale, children }: { storage: KeyValueStorage; initialLocale?: Locale; children: ReactNode }) => {
  const [locale, setLocaleState] = useState<Locale>(initialLocale ?? phoneLocale());

  useEffect(() => {
    let cancelled = false;
    const phone = phoneLocale();
    Promise.all([loadSavedLocale(storage), loadPhoneLocale(storage)]).then(([saved, lastPhone]) => {
      if (cancelled) return;
      const next = resolveLocale({ saved, lastPhone, phone });
      setLocaleState(next);
      if (next !== saved) void saveLocale(storage, next);
      if (lastPhone !== phone) void savePhoneLocale(storage, phone);
    });
    return () => { cancelled = true; };
  }, [storage]);

  const setLocale = useCallback((next: Locale) => { setLocaleState(next); void saveLocale(storage, next); }, [storage]);
  const value = useMemo<I18nValue>(() => {
    const t = createTranslator(locale);
    setActiveTranslator(locale, t); // before the screens below render, so shared code already speaks the new language
    return { locale, t, setLocale };
  }, [locale, setLocale]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};

/** `const t = useT(); t('orders.empty')`. Works without a provider (English), so shared components can be tested alone. */
export const useT = (): Translate => useContext(I18nContext).t;
export const useLocale = (): { locale: Locale; setLocale: (next: Locale) => void } => {
  const { locale, setLocale } = useContext(I18nContext);
  return { locale, setLocale };
};
