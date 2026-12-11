export const locales = ['en', 'th'] as const;
export type Locale = (typeof locales)[number];

export const isLocale = (value: unknown): value is Locale => value === 'en' || value === 'th';

/** Language from a phone's language tag such as "th-TH" or "en-US". Anything that is not Thai gets English. */
export const pickLocale = (tag: string | null | undefined): Locale => (tag?.toLowerCase().startsWith('th') ? 'th' : 'en');

/** The phone's own language, read from the JavaScript runtime. English when the runtime cannot say. */
export const phoneLocale = (): Locale => {
  try { return pickLocale(Intl.DateTimeFormat().resolvedOptions().locale); } catch { return 'en'; }
};
