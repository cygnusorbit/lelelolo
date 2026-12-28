import { z } from 'zod';

/** One translated text as the read functions my_promo_translations and my_notice_translations return it. */
export const TranslatedTextRowSchema = z.object({ entity_id: z.string().uuid(), field: z.enum(['title', 'body']), text_value: z.string() });
export type TranslatedTextRow = z.infer<typeof TranslatedTextRowSchema>;
export type TranslatedTexts = { title?: string; body?: string };

export const groupTranslatedTexts = (rows: readonly TranslatedTextRow[]): Map<string, TranslatedTexts> => {
  const byItem = new Map<string, TranslatedTexts>();
  for (const r of rows) byItem.set(r.entity_id, { ...byItem.get(r.entity_id), [r.field]: r.text_value });
  return byItem;
};

/** A name in the person's language when there is one, else the English name. */
export const nameFrom = (english: string, texts: TranslatedTexts | undefined): string => (texts?.title && texts.title.trim() !== '' ? texts.title : english);

/** English is the base text; every other language, Thai included, comes from the translated texts (step 5d-1). The old Thai columns stay as a fallback until they are dropped. */
export const translatedFor = (language: string, texts: TranslatedTexts | undefined): TranslatedTexts | undefined => (language === 'en' ? undefined : texts);
