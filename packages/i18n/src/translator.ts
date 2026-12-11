import i18next from 'i18next';
import { en, type TranslationKey } from './messages/en';
import { th } from './messages/th';
import type { Locale } from './locale';

export type TranslateParams = Record<string, string | number>;
/** Turns a message key into text in the current language. Missing Thai text falls back to English, never to the key. */
export type Translate = (key: TranslationKey, params?: TranslateParams) => string;

const resources = { en: { translation: en }, th: { translation: th } };

/** A translator for one language. No global state, so tests and screens can each have their own. */
export const createTranslator = (locale: Locale): Translate => {
  const instance = i18next.createInstance();
  void instance.init({
    lng: locale,
    fallbackLng: 'en',
    compatibilityJSON: 'v3',
    resources,
    keySeparator: false,
    nsSeparator: false,
    interpolation: { escapeValue: false },
    initImmediate: false,
    returnNull: false,
  });
  return (key, params) => instance.t(key, params) as string;
};

export const allMessages = { en, th } as const;
