"""Patch 232: Country default language (migration 0068). A person who never picked a language in the app gets their Country's default language."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("232_country_language")

p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0067_countries.sql'));", "  await db.exec(migration('0067_countries.sql'));\n  await db.exec(migration('0068_country_language.sql'));")
p.replace_once("packages/db-tests/src/countries.test.ts", "  it('a territory with no country uses the platform colours', async () => {", """  it('my_default_language follows the territory country', async () => {
    const lang = async (who: string) => (await as<{ l: string | null }>(db, who, 'select public.my_default_language() as l'))[0]!.l;
    expect(await lang(ID.custA)).toBe('th');
    await su(`update countries set default_language = 'en' where code = 'TH'`);
    expect(await lang(ID.custA)).toBe('en');
    await su(`update franchises set country_id = null where id = '${ID.fA}'`);
    expect(await lang(ID.custA)).toBeNull();
    expect(await errorOf(db, 'anon', 'select public.my_default_language()')).not.toBeNull();
  });
  it('a territory with no country uses the platform colours', async () => {""")

# i18n: pure rule, storage flag, provider
p.replace_once("packages/i18n/src/locale.ts", "export const isLocale =", """/**
 * Whether the Country's default language may replace the current one. Never when the person picked a language in the app,
 * and never when the phone's own language setting changed since the last start (that change wins, see resolveLocale).
 */
export const mayApplyCountryDefault = ({ chosen, phoneChanged }: { chosen: boolean; phoneChanged: boolean }): boolean => !chosen && !phoneChanged;

export const isLocale =""")
p.replace_once("packages/i18n/src/storage.ts", "export const PHONE_LOCALE_KEY = 'lelelolo.phoneLocale';", """export const PHONE_LOCALE_KEY = 'lelelolo.phoneLocale';
/** Set only when the person picks a language in the app, so a language that was filled in automatically can still follow the Country. */
export const LOCALE_CHOSEN_KEY = 'lelelolo.localeChosen';

export const loadLocaleChosen = async (storage: KeyValueStorage): Promise<boolean> => {
  try { return (await storage.getItem(LOCALE_CHOSEN_KEY)) === '1'; } catch { return false; }
};

export const saveLocaleChosen = async (storage: KeyValueStorage): Promise<void> => {
  try { await storage.setItem(LOCALE_CHOSEN_KEY, '1'); } catch { /* the choice still stands for this session */ }
};""")
I = "packages/i18n/src/I18nProvider.tsx"
p.replace_once(I, "import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';", "import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';")
p.replace_once(I, "import { phoneLocale, resolveLocale, type Locale } from './locale';\nimport { loadPhoneLocale, loadSavedLocale, saveLocale, savePhoneLocale, type KeyValueStorage } from './storage';", "import { mayApplyCountryDefault, phoneLocale, resolveLocale, type Locale } from './locale';\nimport { loadLocaleChosen, loadPhoneLocale, loadSavedLocale, saveLocale, saveLocaleChosen, savePhoneLocale, type KeyValueStorage } from './storage';")
p.replace_once(I, "type I18nValue = { locale: Locale; t: Translate; setLocale: (next: Locale) => void };", "type I18nValue = { locale: Locale; t: Translate; setLocale: (next: Locale) => void; applyCountryDefault: (next: Locale) => Promise<void> };")
p.replace_once(I, "const I18nContext = createContext<I18nValue>({ locale: 'en', t: english, setLocale: () => undefined });", "const I18nContext = createContext<I18nValue>({ locale: 'en', t: english, setLocale: () => undefined, applyCountryDefault: async () => undefined });")
p.replace_once(I, "  const [locale, setLocaleState] = useState<Locale>(initialLocale ?? phoneLocale());\n", "  const [locale, setLocaleState] = useState<Locale>(initialLocale ?? phoneLocale());\n  const startup = useRef<Promise<{ chosen: boolean; phoneChanged: boolean }>>(Promise.resolve({ chosen: true, phoneChanged: false }));\n  const picked = useRef(false);\n")
p.replace_once(I, "    Promise.all([loadSavedLocale(storage), loadPhoneLocale(storage)]).then(([saved, lastPhone]) => {\n      if (cancelled) return;", "    startup.current = Promise.all([loadLocaleChosen(storage), loadPhoneLocale(storage)]).then(([chosen, lastPhone]) => ({ chosen, phoneChanged: lastPhone !== null && lastPhone !== phone }));\n    Promise.all([loadSavedLocale(storage), loadPhoneLocale(storage)]).then(([saved, lastPhone]) => {\n      if (cancelled) return;")
p.replace_once(I, "  const setLocale = useCallback((next: Locale) => { setLocaleState(next); void saveLocale(storage, next); }, [storage]);\n  const value = useMemo<I18nValue>(() => {\n    const t = createTranslator(locale);\n    setActiveTranslator(locale, t); // before the screens below render, so shared code already speaks the new language\n    return { locale, t, setLocale };\n  }, [locale, setLocale]);",
"""  const setLocale = useCallback((next: Locale) => { picked.current = true; setLocaleState(next); void saveLocale(storage, next); void saveLocaleChosen(storage); }, [storage]);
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
  }, [locale, setLocale, applyCountryDefault]);""")
p.replace_once(I, "export const useLocale = (): { locale: Locale; setLocale: (next: Locale) => void } => {\n  const { locale, setLocale } = useContext(I18nContext);\n  return { locale, setLocale };\n};", "export const useLocale = (): { locale: Locale; setLocale: (next: Locale) => void } => {\n  const { locale, setLocale } = useContext(I18nContext);\n  return { locale, setLocale };\n};\n/** For the one component that reads the Country's language from the server and offers it; screens use useLocale. */\nexport const useCountryLanguage = (): ((next: Locale) => Promise<void>) => useContext(I18nContext).applyCountryDefault;")
p.replace_once("packages/i18n/src/i18n.test.ts", "import { allMessages, createTranslator, isLocale,", "import { allMessages, createTranslator, isLocale, mayApplyCountryDefault,")
p.replace_once("packages/i18n/src/i18n.test.ts", "describe('message catalogs', () => {", """describe('country default language', () => {
  it('applies only when the person never picked a language and the phone setting did not change', () => {
    expect(mayApplyCountryDefault({ chosen: false, phoneChanged: false })).toBe(true);
    expect(mayApplyCountryDefault({ chosen: true, phoneChanged: false })).toBe(false);
    expect(mayApplyCountryDefault({ chosen: false, phoneChanged: true })).toBe(false);
  });
});

describe('message catalogs', () => {""")

# supabase API
p.replace_once("packages/supabase/src/appearance.ts", "  /** The text settings (size, weight, font)", """  /** The language of this user's territory's Country, or null when the territory has no Country. */
  async countryLanguage(): Promise<ApiResult<'en' | 'th' | null>> {
    const { data, error } = await client.rpc('my_default_language');
    if (error) return failed(error);
    return data === 'en' || data === 'th' || data === null ? ok(data) : unexpected();
  },
  /** The text settings (size, weight, font)""")

# apps
for app, auth in (("customer", "../src/state/session"), ("vendor", "../src/state/AuthProvider")):
    L = f"apps/{app}/app/_layout.tsx"
    p.replace_once(L, "import { I18nProvider, useT } from '@lelelolo/i18n';", "import { I18nProvider, useCountryLanguage, useT } from '@lelelolo/i18n';")
    p.replace_once(L, "export default function RootLayout() {", """/** Once signed in, a person who never picked a language gets the language of their territory's Country (website: Admin, Countries). */
const CountryLanguage = () => {
  const apis = useApis();
  const { status } = useAuth();
  const apply = useCountryLanguage();
  useEffect(() => {
    if (!apis || status !== 'signed_in') return;
    let alive = true;
    void apis.appearance.countryLanguage().then((r) => { if (alive && r.ok && r.data) void apply(r.data); });
    return () => { alive = false; };
  }, [apis, status, apply]);
  return null;
};

export default function RootLayout() {""")
    p.replace_once(L, "            <PushRegistration />", "            <PushRegistration />\n            <CountryLanguage />")
p.replace_once("apps/customer/app/_layout.tsx", "import { useMemo, type ReactNode } from 'react';", "import { useEffect, useMemo, type ReactNode } from 'react';")
p.replace_once("apps/vendor/app/_layout.tsx", "import { useMemo } from 'react';", "import { useEffect, useMemo } from 'react';")
p.apply()
