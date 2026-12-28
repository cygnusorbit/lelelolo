import i18next from 'i18next';
import { en, type TranslationKey } from './messages/en';
import { th } from './messages/th';

export type TranslateParams = Record<string, string | number>;
/** Turns a message key into text in the current language. Missing Thai text falls back to English, never to the key. */
export type Translate = (key: TranslationKey, params?: TranslateParams) => string;

/**
 * A translator for one language. English and Thai are bundled; `extra` is wording added from the app_texts table (Master: App wording).
 * It adds a language the app has no bundled wording for, or replaces single Thai texts. A key with no text falls back to English.
 */
export const createTranslator = (language: string, extra?: Readonly<Record<string, string>>): Translate => {
  const added = language !== 'en' && extra ? { ...extra } : null;
  const resources: Record<string, { translation: Record<string, string> }> = { en: { translation: en }, th: { translation: language === 'th' && added ? { ...th, ...added } : th } };
  if (added && language !== 'th') resources[language] = { translation: added };
  const instance = i18next.createInstance();
  void instance.init({
    lng: language,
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
