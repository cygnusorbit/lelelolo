"""Patch 283: Translations step 5a. The app's language can be any language the Master added; wording stays English/Thai until step 5b. Migration 0084 is already written and applied."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("283_any_language")
p.create("packages/i18n/src/languages.test.ts", r"""import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, getContentLanguage, isLanguageCode, loadSavedLanguage, resolveLocale, saveLocale, setActiveTranslator, wordingLocale } from './index';

const memory = () => {
  const data = new Map<string, string>();
  return { getItem: async (k: string) => data.get(k) ?? null, setItem: async (k: string, v: string) => { data.set(k, v); } };
};
afterEach(() => setActiveTranslator('en', createTranslator('en')));

describe('any language', () => {
  it('knows what a language code looks like', () => {
    for (const ok of ['en', 'th', 'vi', 'fil', 'zh-Hant']) expect(isLanguageCode(ok)).toBe(true);
    for (const bad of ['', 'E', 'english', 'vi_VN', 'zh-', null, 3]) expect(isLanguageCode(bad)).toBe(false);
  });
  it('shows the wording it has, and English for every other language', () => {
    expect(wordingLocale('th')).toBe('th');
    expect(wordingLocale('en')).toBe('en');
    expect(wordingLocale('vi')).toBe('en');
  });
  it('the saved language wins over the phone unless the phone setting changed', () => {
    expect(resolveLocale({ saved: 'vi', lastPhone: 'en', phone: 'en' })).toBe('vi');
    expect(resolveLocale({ saved: 'vi', lastPhone: 'en', phone: 'th' })).toBe('th');
    expect(resolveLocale({ saved: null, lastPhone: null, phone: 'th' })).toBe('th');
  });
  it('remembers any language and ignores a saved value that is not a code', async () => {
    const storage = memory();
    await saveLocale(storage, 'vi');
    expect(await loadSavedLanguage(storage)).toBe('vi');
    await storage.setItem('lelelolo.locale', 'Vietnamese!');
    expect(await loadSavedLanguage(storage)).toBeNull();
  });
  it('shared code reads the language for typed content, while the wording stays English', () => {
    setActiveTranslator('en', createTranslator('en'), 'vi');
    expect(getContentLanguage()).toBe('vi');
    setActiveTranslator('th', createTranslator('th'));
    expect(getContentLanguage()).toBe('th');
  });
});
""")
L = "packages/i18n/src/locale.ts"
p.replace_once(L, "export const isLocale = (value: unknown): value is Locale => value === 'en' || value === 'th';", """export const isLocale = (value: unknown): value is Locale => value === 'en' || value === 'th';

/** Any language the Master added on the Languages page (en, th, vi, zh-Hant). */
export const isLanguageCode = (value: unknown): value is string => typeof value === 'string' && /^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$/.test(value);

/** The app's own wording exists for English and Thai. Every other language shows English wording until its wording is added (step 5b). */
export const wordingLocale = (language: string): Locale => (isLocale(language) ? language : 'en');""")
p.replace_once(L, "{ saved: Locale | null; lastPhone: Locale | null; phone: Locale }): Locale =>", "{ saved: string | null; lastPhone: Locale | null; phone: Locale }): string =>")
St = "packages/i18n/src/storage.ts"
p.replace_once(St, "import { isLocale, type Locale } from './locale';", "import { isLanguageCode, isLocale, type Locale } from './locale';")
p.replace_once(St, "export const saveLocale = async (storage: KeyValueStorage, locale: Locale): Promise<void> => {", """/** The language the person chose last time (any language code), or null when they never chose or storage failed. */
export const loadSavedLanguage = async (storage: KeyValueStorage): Promise<string | null> => {
  try {
    const saved = await storage.getItem(LOCALE_KEY);
    return isLanguageCode(saved) ? saved : null;
  } catch { return null; }
};

export const saveLocale = async (storage: KeyValueStorage, locale: string): Promise<void> => {""")
A = "packages/i18n/src/active.ts"
p.replace_once(A, "let activeLocale: Locale = 'en';\n", "let activeLocale: Locale = 'en';\nlet activeLanguage = 'en';\n")
p.replace_once(A, "export const setActiveTranslator = (locale: Locale, translator: Translate): void => { activeLocale = locale; active = translator; };", "export const setActiveTranslator = (locale: Locale, translator: Translate, language: string = locale): void => { activeLocale = locale; active = translator; activeLanguage = language; };")
p.replace_once(A, "/** The language Promos and Notices are shown in. Today the phone's language; step 5 lets it be any language the Master switched on. */\nexport const getContentLanguage = (): string => activeLocale;", "/** The language the person chose, which may be any language the Master added. Promos, Notices and typed content follow it; the app wording follows getActiveLocale. */\nexport const getContentLanguage = (): string => activeLanguage;")
P = "packages/i18n/src/I18nProvider.tsx"
p.replace_once(P, "import { mayApplyCountryDefault, phoneLocale, resolveLocale, type Locale } from './locale';", "import { mayApplyCountryDefault, phoneLocale, resolveLocale, wordingLocale, type Locale } from './locale';")
p.replace_once(P, "import { loadLocaleChosen, loadPhoneLocale, loadSavedLocale, saveLocale,", "import { loadLocaleChosen, loadPhoneLocale, loadSavedLanguage, saveLocale,")
p.replace_once(P, "type I18nValue = { locale: Locale; t: Translate; setLocale: (next: Locale) => void; applyCountryDefault: (next: Locale) => Promise<void> };", "type I18nValue = { language: string; locale: Locale; t: Translate; setLanguage: (next: string) => void; setLocale: (next: Locale) => void; applyCountryDefault: (next: string) => Promise<void> };")
p.replace_once(P, "createContext<I18nValue>({ locale: 'en', t: english, setLocale: () => undefined, applyCountryDefault: async () => undefined });", "createContext<I18nValue>({ language: 'en', locale: 'en', t: english, setLanguage: () => undefined, setLocale: () => undefined, applyCountryDefault: async () => undefined });")
p.replace_once(P, "  const [locale, setLocaleState] = useState<Locale>(initialLocale ?? phoneLocale());", "  const [language, setLanguageState] = useState<string>(initialLocale ?? phoneLocale());\n  /** The wording language: English or Thai. Any other chosen language shows English wording for now (step 5b adds more). */\n  const locale = wordingLocale(language);")
p.replace_once(P, "Promise.all([loadSavedLocale(storage), loadPhoneLocale(storage)])", "Promise.all([loadSavedLanguage(storage), loadPhoneLocale(storage)])")
p.replace_once(P, "      setLocaleState(next);\n      if (next !== saved)", "      setLanguageState(next);\n      if (next !== saved)")
p.replace_once(P, "const setLocale = useCallback((next: Locale) => { picked.current = true; setLocaleState(next);", "const setLanguage = useCallback((next: string) => { picked.current = true; setLanguageState(next);")
p.replace_once(P, "const applyCountryDefault = useCallback(async (next: Locale) => {", "const applyCountryDefault = useCallback(async (next: string) => {")
p.replace_once(P, "    setLocaleState(next);\n    void saveLocale(storage, next);\n", "    setLanguageState(next);\n    void saveLocale(storage, next);\n")
p.replace_once(P, "setActiveTranslator(locale, t); //", "setActiveTranslator(locale, t, language); //")
p.replace_once(P, "    return { locale, t, setLocale, applyCountryDefault };\n  }, [locale, setLocale, applyCountryDefault]);", "    return { language, locale, t, setLanguage, setLocale: setLanguage, applyCountryDefault };\n  }, [language, locale, setLanguage, applyCountryDefault]);")
p.replace_once(P, "/** For the one component that reads the Country's language from the server and offers it; screens use useLocale. */\nexport const useCountryLanguage = (): ((next: Locale) => Promise<void>) => useContext(I18nContext).applyCountryDefault;", """/** The language the person chose (any language the Master added) and the way to change it. useLocale gives the wording language (English or Thai) instead. */
export const useLanguage = (): { language: string; setLanguage: (next: string) => void } => {
  const { language, setLanguage } = useContext(I18nContext);
  return { language, setLanguage };
};
/** For the one component that reads the Country's language from the server and offers it; screens use useLocale. */
export const useCountryLanguage = (): ((next: string) => Promise<void>) => useContext(I18nContext).applyCountryDefault;""")
M = "packages/i18n/src/messages/"
p.replace_once(M + "en.ts", "  'lang.aiWarn': 'AI-generated translations may not always be perfect.',\n", "  'lang.aiWarn': 'AI-generated translations may not always be perfect.',\n  'lang.pick': 'Languages',\n  'lang.englishNote': 'The app text for this language is shown in English for now. Promos, notices and shop text follow your choice.',\n")
p.replace_once(M + "th.ts", "  'lang.aiWarn': 'คำแปลที่สร้างด้วย AI อาจไม่ถูกต้องเสมอไป',\n", "  'lang.aiWarn': 'คำแปลที่สร้างด้วย AI อาจไม่ถูกต้องเสมอไป',\n  'lang.pick': 'ภาษา',\n  'lang.englishNote': 'ข้อความในแอปสำหรับภาษานี้ยังแสดงเป็นภาษาอังกฤษ ส่วนโปรโมชั่น ประกาศ และข้อความร้านค้าจะเป็นไปตามภาษาที่คุณเลือก',\n")
p.rewrite("packages/ui/src/LanguageViews.tsx", r"""import { Linking, Platform, Text, View } from 'react-native';
import { isLocale, languageName, useLanguage, useLocale, useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import type { LanguageOption } from '@lelelolo/types';
import { useAutoTranslateSetting } from './AutoTranslate';
import { Chip } from './Chip';
import { LanguageToggle } from './LanguageToggle';
import { MenuGroup, MenuRow } from './HomeViews';
import { ToggleSwitch } from './ToggleSwitch';

/**
 * The Language page (Grab pattern). On iPhone the row opens the phone's own Settings page for this app, where the person picks the app language.
 * Below it, the languages the person's Country offers (from the Languages page of the website) as chips: a language that has no app wording yet shows the app in English,
 * while Promos and Notices follow the choice. When the list is not there (no connection), Android keeps the Thai switch.
 * Where translation is available (the customer app) it also has the AI Translate switch, with the note that translations may not be perfect.
 */
export const LanguageSettings = ({ languages = null }: { languages?: readonly LanguageOption[] | null }) => {
  const t = useT();
  const { locale } = useLocale();
  const { language, setLanguage } = useLanguage();
  const { available, enabled, setEnabled } = useAutoTranslateSetting();
  const list = languages && languages.length > 1 ? languages : null;
  return (
    <View style={{ gap: spacing.lg }}>
      {Platform.OS === 'ios' ? (
        <MenuGroup>
          <MenuRow icon="globe-outline" label={t('lang.app')} detail={languageName(locale)} onPress={() => { void Linking.openSettings(); }} />
        </MenuGroup>
      ) : list ? null : <LanguageToggle />}
      {list ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ ...nativeText.label }}>{t('lang.pick')}</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {list.map((l) => <Chip key={l.code} label={l.nativeName} selected={l.code === language} onPress={() => setLanguage(l.code)} />)}
          </View>
          {isLocale(language) ? null : <Text style={{ ...nativeText.caption }}>{t('lang.englishNote')}</Text>}
        </View>
      ) : null}
      {available ? (
        <View style={{ gap: spacing.xs }}>
          <ToggleSwitch label={t('lang.ai')} value={enabled} onValueChange={setEnabled} />
          <Text style={{ ...nativeText.bodyMuted }}>{t('lang.aiBody')}</Text>
          <Text style={{ ...nativeText.caption }}>{t('lang.aiWarn')}</Text>
        </View>
      ) : null}
    </View>
  );
};
""", "9dc46a1ed08c28160c4407bae16e2db2957cb9f2")
T = "packages/ui/src/AutoTranslate.tsx"
p.replace_once(T, "import { useLocale, type KeyValueStorage } from '@lelelolo/i18n';", "import { useLanguage, type KeyValueStorage } from '@lelelolo/i18n';")
p.replace_once(T, "  const { locale } = useLocale();", "  const { language: locale } = useLanguage();")
p.replace_once(T, "    const target = batch[0]!.slice(0, 2) as TranslateTarget;\n    const texts = batch.map((k) => k.slice(3));", "    const target: TranslateTarget = batch[0]!.slice(0, batch[0]!.indexOf('|'));\n    const texts = batch.map((k) => k.slice(k.indexOf('|') + 1));")
PS = "packages/supabase/src/push.ts"
p.replace_once(PS, "export type PushLocale = 'en' | 'th';", "/** The phone's language code. The database saves it only when the Master switched that language on, otherwise English. */\nexport type PushLocale = string;")
AP = "packages/supabase/src/appearance.ts"
p.replace_once(AP, "import { parseCountrySettings,", "import { LanguageRowSchema, toLanguageOption, type LanguageOption, parseCountrySettings,")
p.replace_once(AP, "import { failed, ok, unexpected, type ApiResult } from './result';", "import { isLanguageCode } from '@lelelolo/i18n';\nimport { failed, ok, unexpected, type ApiResult } from './result';")
p.replace_once(AP, "async countryLanguage(): Promise<ApiResult<'en' | 'th' | null>> {", "async countryLanguage(): Promise<ApiResult<string | null>> {")
p.replace_once(AP, "    return data === 'en' || data === 'th' || data === null ? ok(data) : unexpected();\n  },", """    return data === null || isLanguageCode(data) ? ok(data) : unexpected();
  },
  /** The languages the apps offer this person: their Country's languages in the Master's order, or every active language when they have no Country. */
  async myLanguages(): Promise<ApiResult<LanguageOption[]>> {
    const { data, error } = await client.rpc('my_languages');
    if (error) return failed(error);
    const parsed = z.array(LanguageRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map(toLanguageOption)) : unexpected();
  },""")
for app, src in (("customer", "customer/src/state/PushRegistration.tsx"), ("vendor", "vendor/src/state/PushRegistration.tsx")):
    f = "apps/" + src
    if app == "customer":
        p.replace_once(f, "import { useLocale, type Locale } from '@lelelolo/i18n';", "import { useLanguage } from '@lelelolo/i18n';")
        p.replace_n(f, "  const { locale } = useLocale();", "  const { language: locale } = useLanguage();", 3)
    else:
        p.replace_once(f, "import { translate, useLocale, type Locale } from '@lelelolo/i18n';", "import { translate, useLanguage } from '@lelelolo/i18n';")
        p.replace_n(f, "  const { locale } = useLocale();", "  const { language: locale } = useLanguage();", 2)
    p.replace_once(f, "const loadNativePush = async (locale: Locale)", "const loadNativePush = async (locale: string)")
import hashlib
p.rewrite("apps/customer/app/language.tsx", r"""import { useEffect, useState } from 'react';
import { LanguageSettings, Screen } from '@lelelolo/ui';
import type { LanguageOption } from '@lelelolo/types';
import { useApis } from '../src/state/session';

/** Language: the app language (opens the phone's Settings on iPhone) and the list of languages the person's Country offers. */
export default function Language() {
  const apis = useApis();
  const [languages, setLanguages] = useState<LanguageOption[] | null>(null);
  useEffect(() => {
    if (!apis) return;
    let alive = true;
    void apis.appearance.myLanguages().then((r) => { if (alive && r.ok) setLanguages(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return (
    <Screen scroll>
      <LanguageSettings languages={languages} />
    </Screen>
  );
}
""", "dc492d24eecac6e229ec0912bfb68e54d1eddc3a")
p.rewrite("apps/vendor/app/language.tsx", r"""import { useEffect, useState } from 'react';
import { LanguageSettings, Screen } from '@lelelolo/ui';
import type { LanguageOption } from '@lelelolo/types';
import { useApis } from '../src/state/AuthProvider';

/** Language: the app language (opens the phone's Settings on iPhone) and the list of languages the person's Country offers. */
export default function Language() {
  const apis = useApis();
  const [languages, setLanguages] = useState<LanguageOption[] | null>(null);
  useEffect(() => {
    if (!apis) return;
    let alive = true;
    void apis.appearance.myLanguages().then((r) => { if (alive && r.ok) setLanguages(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return (
    <Screen scroll>
      <LanguageSettings languages={languages} />
    </Screen>
  );
}
""", "dc492d24eecac6e229ec0912bfb68e54d1eddc3a")
p.replace_once("docs/STATUS.md", "- Translations, step 4 of 5", "- Translations, step 5a of 5 (2026-12-19, patch 283, migration 0084 on TEST): the app's language can be any language the Master added. The Language page lists the Country's languages (Languages page of the website) as chips; a language with no app wording yet shows the app in English while Promos, Notices and vendor text follow the choice; the phone registers that language for push; Country default language can be any code. Android no longer needs the Thai switch when the list loads. NOT done: app wording for new languages (5b), the other _th tables (5c), dropping _th (5d). iPhone's own Settings language row still only knows the languages declared in the build. Not seen on a phone.\n- Translations, step 4 of 5")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-19  Translations (step 5a of 5): the Language page lists the Country's languages; any language can be chosen (app text stays English until its wording is added); push follows the chosen language.\n")
p.apply()
