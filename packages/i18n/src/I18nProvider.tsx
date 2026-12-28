import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { setActiveTranslator } from './active';
import { mayApplyCountryDefault, phoneLocale, resolveLocale, wordingLocale, type Locale } from './locale';
import { loadLocaleChosen, loadPhoneLocale, loadSavedLanguage, saveLocale, saveLocaleChosen, savePhoneLocale, type KeyValueStorage } from './storage';
import { createTranslator, type Translate } from './translator';
import { syncWording, type WordingSource } from './wording';

type I18nValue = { language: string; locale: Locale; t: Translate; setLanguage: (next: string) => void; setLocale: (next: Locale) => void; applyCountryDefault: (next: string) => Promise<void> };

const english = createTranslator('en');
const I18nContext = createContext<I18nValue>({ language: 'en', locale: 'en', t: english, setLanguage: () => undefined, setLocale: () => undefined, applyCountryDefault: async () => undefined });

/**
 * Put once at the very top of each app. The language is the phone's own language when that changed since the last start (the person picked it in the phone's Settings),
 * otherwise the one the person chose last time, otherwise the phone's own language.
 * Pass `initialLocale` only in tests. Pass `wording` to download the app wording of languages beyond English and Thai (Master: App wording); it is saved on the phone and downloaded again only when it changed.
 */
export const I18nProvider = ({ storage, initialLocale, wording, children }: { storage: KeyValueStorage; initialLocale?: Locale; wording?: WordingSource; children: ReactNode }) => {
  const [language, setLanguageState] = useState<string>(initialLocale ?? phoneLocale());
  /** The bundled wording language: English or Thai. A language added by the Master shows its downloaded wording (below) over English. */
  const locale = wordingLocale(language);
  const [added, setAdded] = useState<{ language: string; texts: Record<string, string> } | null>(null);
  const startup = useRef<Promise<{ chosen: boolean; phoneChanged: boolean }>>(Promise.resolve({ chosen: true, phoneChanged: false }));
  const picked = useRef(false);

  useEffect(() => {
    let cancelled = false;
    const phone = phoneLocale();
    startup.current = Promise.all([loadLocaleChosen(storage), loadPhoneLocale(storage)]).then(([chosen, lastPhone]) => ({ chosen, phoneChanged: lastPhone !== null && lastPhone !== phone }));
    Promise.all([loadSavedLanguage(storage), loadPhoneLocale(storage)]).then(([saved, lastPhone]) => {
      if (cancelled) return;
      const next = resolveLocale({ saved, lastPhone, phone });
      setLanguageState(next);
      if (next !== saved) void saveLocale(storage, next);
      if (lastPhone !== phone) void savePhoneLocale(storage, phone);
    });
    return () => { cancelled = true; };
  }, [storage]);

  useEffect(() => {
    if (!wording || language === 'en') { setAdded(null); return; }
    let cancelled = false;
    setAdded(null);
    void syncWording({ storage, source: wording, language, apply: (texts) => setAdded({ language, texts }), cancelled: () => cancelled });
    return () => { cancelled = true; };
  }, [storage, wording, language]);

  const setLanguage = useCallback((next: string) => { picked.current = true; setLanguageState(next); void saveLocale(storage, next); void saveLocaleChosen(storage); }, [storage]);
  /** The language of the person's Country. Does nothing once the person picked a language, or when the phone's own language setting just changed. */
  const applyCountryDefault = useCallback(async (next: string) => {
    const { chosen, phoneChanged } = await startup.current;
    if (picked.current || !mayApplyCountryDefault({ chosen, phoneChanged })) return;
    setLanguageState(next);
    void saveLocale(storage, next);
  }, [storage]);
  const value = useMemo<I18nValue>(() => {
    const texts = added && added.language === language ? added.texts : undefined;
    const t = createTranslator(texts ? language : locale, texts);
    setActiveTranslator(locale, t, language); // before the screens below render, so shared code already speaks the new language
    return { language, locale, t, setLanguage, setLocale: setLanguage, applyCountryDefault };
  }, [language, locale, added, setLanguage, applyCountryDefault]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
};

/** `const t = useT(); t('orders.empty')`. Works without a provider (English), so shared components can be tested alone. */
export const useT = (): Translate => useContext(I18nContext).t;
export const useLocale = (): { locale: Locale; setLocale: (next: Locale) => void } => {
  const { locale, setLocale } = useContext(I18nContext);
  return { locale, setLocale };
};
/** The language the person chose (any language the Master added) and the way to change it. useLocale gives the wording language (English or Thai) instead. */
export const useLanguage = (): { language: string; setLanguage: (next: string) => void } => {
  const { language, setLanguage } = useContext(I18nContext);
  return { language, setLanguage };
};
/** For the one component that reads the Country's language from the server and offers it; screens use useLocale. */
export const useCountryLanguage = (): ((next: string) => Promise<void>) => useContext(I18nContext).applyCountryDefault;
