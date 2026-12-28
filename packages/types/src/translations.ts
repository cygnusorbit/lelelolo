import { z } from 'zod';

/** The items whose texts can be written in many languages so far. One more item type is one more entry here, in the database check, and in migration 0080's functions. */
export const TRANSLATABLE_ENTITIES = ['promo', 'notice', 'category', 'tier', 'badge', 'country', 'franchise'] as const;
export type TranslatableEntity = (typeof TRANSLATABLE_ENTITIES)[number];
export const TRANSLATABLE_FIELDS = ['title', 'body'] as const;
export type TranslatableField = (typeof TRANSLATABLE_FIELDS)[number];

/** The longest text a field may hold. Same numbers as app.translation_limit in the database; packages/db-tests checks they agree. */
export const translationLimit = (entity: TranslatableEntity, field: TranslatableField): number => (entity === 'category' && field === 'body' ? 500 : entity === 'badge' ? 40 : entity === 'franchise' ? 400 : entity === 'tier' ? (field === 'title' ? 30 : 600) : field === 'title' ? 60 : entity === 'promo' ? 160 : 300);

export const LanguageRowSchema = z.object({
  code: z.string().regex(/^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$/),
  name_en: z.string(),
  native_name: z.string(),
  right_to_left: z.boolean(),
  position: z.number().int(),
});
export type LanguageOption = { code: string; nameEn: string; nativeName: string; rightToLeft: boolean };
export const toLanguageOption = (r: z.infer<typeof LanguageRowSchema>): LanguageOption => ({ code: r.code, nameEn: r.name_en, nativeName: r.native_name, rightToLeft: r.right_to_left });

export const TranslationRowSchema = z.object({
  field: z.enum(TRANSLATABLE_FIELDS),
  language_code: z.string(),
  text_value: z.string(),
  source: z.enum(['typed', 'machine']),
});
export type TranslationRow = z.infer<typeof TranslationRowSchema>;

/** For one language, which fields have a text, so the chip can say "3 of 50 languages written" and mark what is missing. */
export const languageProgress = (languages: readonly LanguageOption[], rows: readonly TranslationRow[], base: Readonly<Record<TranslatableField, string>>): { done: number; total: number; missing: string[] } => {
  const needed = TRANSLATABLE_FIELDS.filter((f) => base[f].trim() !== '');
  const others = languages.filter((l) => l.code !== 'en');
  const missing = others.filter((l) => needed.some((f) => !rows.some((r) => r.language_code === l.code && r.field === f))).map((l) => l.code);
  return { done: others.length - missing.length, total: others.length, missing };
};
