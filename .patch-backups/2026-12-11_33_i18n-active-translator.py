"""Phase 7b step 1: shared (non-screen) code needs words too. The language provider keeps one 'active translator' that plain functions
(order labels, error messages, form checks) can call without being React components. Default is English, so every existing test keeps passing.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_33_i18n-active-translator.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("i18n-active-translator")
D = "packages/i18n/src/"

p.create(D + "active.ts", """import type { TranslationKey } from './messages/en';
import { allMessages, createTranslator, type Translate } from './translator';
import type { Locale } from './locale';

let activeLocale: Locale = 'en';
let active: Translate = createTranslator('en');

/** Called by the language provider whenever the language changes. Plain (non-React) code reads it through `translate`. */
export const setActiveTranslator = (locale: Locale, translator: Translate): void => { activeLocale = locale; active = translator; };
export const getActiveLocale = (): Locale => activeLocale;

/** Text in the current language, for code that is not a React component (error messages, labels built by shared functions). */
export const translate: Translate = (key, params) => active(key, params);

/** Maps each name to a message key and reads the text when asked, so the same constant shows the right language after a switch. */
export const labelMap = <K extends string>(keys: Readonly<Record<K, TranslationKey>>): Readonly<Record<K, string>> => {
  const out = {} as Record<K, string>;
  for (const name of Object.keys(keys) as K[]) Object.defineProperty(out, name, { enumerable: true, get: () => translate(keys[name]) });
  return out;
};

const isKey = (text: string): text is TranslationKey => Object.prototype.hasOwnProperty.call(allMessages.en, text);

/** Form checks (zod) carry a message key; this turns it into text. Anything that is not a key is returned as it is. */
export const messageText = (message: string | undefined, fallback: TranslationKey): string => (message === undefined ? translate(fallback) : isKey(message) ? translate(message) : message);
""")
p.replace_once(D + "index.ts", "export * from './translator';", "export * from './translator';\nexport * from './active';")
p.replace_once(D + "I18nProvider.tsx", "import { phoneLocale, type Locale } from './locale';", "import { setActiveTranslator } from './active';\nimport { phoneLocale, type Locale } from './locale';")
p.replace_once(D + "I18nProvider.tsx",
"  const value = useMemo<I18nValue>(() => ({ locale, t: createTranslator(locale), setLocale }), [locale, setLocale]);",
"""  const value = useMemo<I18nValue>(() => {
    const t = createTranslator(locale);
    setActiveTranslator(locale, t); // before the screens below render, so shared code already speaks the new language
    return { locale, t, setLocale };
  }, [locale, setLocale]);""")
p.finish()
