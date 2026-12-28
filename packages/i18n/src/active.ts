import type { TranslationKey } from './messages/en';
import { allMessages, createTranslator, type Translate } from './translator';
import type { Locale } from './locale';

let activeLocale: Locale = 'en';
let activeLanguage = 'en';
let active: Translate = createTranslator('en');

/** Called by the language provider whenever the language changes. Plain (non-React) code reads it through `translate`. */
export const setActiveTranslator = (locale: Locale, translator: Translate, language: string = locale): void => { activeLocale = locale; active = translator; activeLanguage = language; };
export const getActiveLocale = (): Locale => activeLocale;
/** The language the person chose, which may be any language the Master added. Promos, Notices and typed content follow it; the app wording follows getActiveLocale. */
export const getContentLanguage = (): string => activeLanguage;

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
export const messageText = (message: string | undefined, fallback: TranslationKey): string => {
  if (message === undefined) return translate(fallback);
  const [key = '', value] = message.split('|');
  return isKey(key) ? translate(key, value === undefined ? undefined : { n: value }) : message;
};
