import { TRANSLATABLE_FIELDS, type TranslatableField, type TranslationRow } from '@lelelolo/types';

/** The texts of one item in one language, by field. English is not in here: it stays in the item's own boxes. */
export type FieldTexts = Readonly<Record<TranslatableField, string>>;
export type Texts = Readonly<Record<string, FieldTexts>>;

export const BASE_LANGUAGE = 'en';
const BLANK: FieldTexts = { title: '', body: '' };

export const textOf = (texts: Texts, language: string, field: TranslatableField): string => texts[language]?.[field] ?? '';
export const withText = (texts: Texts, language: string, field: TranslatableField, value: string): Texts => ({ ...texts, [language]: { ...BLANK, ...texts[language], [field]: value } });

/** Fills only the empty places, so a text the person is typing is never replaced by what was loaded. */
export const mergeLoaded = (texts: Texts, rows: readonly TranslationRow[]): Texts =>
  rows.reduce<Texts>((acc, r) => (textOf(acc, r.language_code, r.field) === '' ? withText(acc, r.language_code, r.field, r.text_value) : acc), texts);

/** What exists, as rows (for "Translate all", which fills only what is empty). */
export const existingRows = (texts: Texts): TranslationRow[] =>
  Object.entries(texts).flatMap(([language_code, t]) => TRANSLATABLE_FIELDS.filter((f) => t[f].trim() !== '').map((field) => ({ field, language_code, text_value: t[field], source: 'typed' as const })));

/** The texts to write as translations after the item is saved: every language except English (Thai included). */
export const extraWrites = (texts: Texts): { language: string; field: TranslatableField; text: string }[] =>
  Object.entries(texts).filter(([language]) => language !== BASE_LANGUAGE)
    .flatMap(([language, t]) => TRANSLATABLE_FIELDS.filter((f) => t[f].trim() !== '').map((field) => ({ language, field, text: t[field].trim() })));

/** The first text that is longer than its limit, as a sentence for the person; null when all fit. */
export const tooLongProblem = (texts: Texts, limitOf: (field: TranslatableField) => number): string | null => {
  for (const [language, t] of Object.entries(texts)) {
    for (const f of TRANSLATABLE_FIELDS) {
      if (t[f].length > limitOf(f)) return `The ${f === 'title' ? 'title' : 'text'} in ${language} is longer than ${limitOf(f)} characters.`;
    }
  }
  return null;
};

/** The same texts with every field except `keep` emptied. An item with two editors (a Category's name and its disclaimer) loads both fields into each; this keeps one editor from saving the other's texts. */
export const onlyFields = (texts: Texts, keep: readonly TranslatableField[]): Texts =>
  Object.fromEntries(Object.entries(texts).map(([language, t]) => [language, { title: keep.includes('title') ? t.title : '', body: keep.includes('body') ? t.body : '' }]));
