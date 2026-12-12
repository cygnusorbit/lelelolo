export const locales = ['en', 'th'] as const;
export type Locale = (typeof locales)[number];

/** The name of a language written in that language, for a menu row detail. */
export const languageName = (locale: Locale): string => (locale === 'th' ? 'ไทย' : 'English');

/**
 * Which language to open the app in. The phone's per-app language setting wins when it has changed since the last start;
 * otherwise the person's saved choice, otherwise the phone's language. `lastPhone` is null on the first start after this rule was added.
 */
export const resolveLocale = ({ saved, lastPhone, phone }: { saved: Locale | null; lastPhone: Locale | null; phone: Locale }): Locale => (lastPhone !== null && lastPhone !== phone ? phone : saved ?? phone);

export const isLocale = (value: unknown): value is Locale => value === 'en' || value === 'th';

/** Language from a phone's language tag such as "th-TH" or "en-US". Anything that is not Thai gets English. */
export const pickLocale = (tag: string | null | undefined): Locale => (tag?.toLowerCase().startsWith('th') ? 'th' : 'en');

/** The phone's own language, read from the JavaScript runtime. English when the runtime cannot say. */
export const phoneLocale = (): Locale => {
  try { return pickLocale(Intl.DateTimeFormat().resolvedOptions().locale); } catch { return 'en'; }
};
