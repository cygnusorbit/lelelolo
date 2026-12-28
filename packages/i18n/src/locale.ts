export const locales = ['en', 'th'] as const;
export type Locale = (typeof locales)[number];

/** The name of a language written in that language, for a menu row detail. */
export const languageName = (locale: Locale): string => (locale === 'th' ? 'ไทย' : 'English');

/**
 * Which language to open the app in. The phone's per-app language setting wins when it has changed since the last start;
 * otherwise the person's saved choice, otherwise the phone's language. `lastPhone` is null on the first start after this rule was added.
 */
export const resolveLocale = ({ saved, lastPhone, phone }: { saved: string | null; lastPhone: Locale | null; phone: Locale }): string => (lastPhone !== null && lastPhone !== phone ? phone : saved ?? phone);

/**
 * Whether the Country's default language may replace the current one. Never when the person picked a language in the app,
 * and never when the phone's own language setting changed since the last start (that change wins, see resolveLocale).
 */
export const mayApplyCountryDefault = ({ chosen, phoneChanged }: { chosen: boolean; phoneChanged: boolean }): boolean => !chosen && !phoneChanged;

export const isLocale = (value: unknown): value is Locale => value === 'en' || value === 'th';

/** Any language the Master added on the Languages page (en, th, vi, zh-Hant). */
export const isLanguageCode = (value: unknown): value is string => typeof value === 'string' && /^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$/.test(value);

/** The app's own wording exists for English and Thai. Every other language shows English wording until its wording is added (step 5b). */
export const wordingLocale = (language: string): Locale => (isLocale(language) ? language : 'en');

/** Language from a phone's language tag such as "th-TH" or "en-US". Anything that is not Thai gets English. */
export const pickLocale = (tag: string | null | undefined): Locale => (tag?.toLowerCase().startsWith('th') ? 'th' : 'en');

/** The phone's own language, read from the JavaScript runtime. English when the runtime cannot say. */
export const phoneLocale = (): Locale => {
  try { return pickLocale(Intl.DateTimeFormat().resolvedOptions().locale); } catch { return 'en'; }
};
