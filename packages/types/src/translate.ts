/** Limits for translating vendor-typed text. The same numbers are in supabase/functions/_shared/translate.ts; packages/db-tests checks they agree. */
export const TRANSLATE_LIMITS = { maxTexts: 20, maxChars: 300, dailyTexts: 400 } as const;

/** A language code from the languages table (en, th, vi ...). */
export type TranslateTarget = string;

const THAI = /[฀-๿]/;
const LATIN = /[A-Za-z]/;

/**
 * Is this text worth sending for translation into `target`? Thai text is translated for English readers, and Latin-letter text for Thai readers.
 * Text with neither (numbers, emoji, other scripts), very short text and very long text stay as typed. For any other language we cannot tell by letters, so a text of the right length is worth sending.
 */
export const needsTranslation = (text: string, target: TranslateTarget): boolean => {
  const t = text.trim();
  if (t.length < 2 || t.length > TRANSLATE_LIMITS.maxChars) return false;
  if (target === 'th') return !THAI.test(t) && LATIN.test(t);
  return target === 'en' ? THAI.test(t) : true;
};
