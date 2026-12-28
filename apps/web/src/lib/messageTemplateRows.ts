import type { MessageTemplate, MessageTemplateText } from '@lelelolo/supabase';

/** One line of the Message templates page: a message in English and what the chosen language has for it. */
export type TemplateRow = { key: string; english: MessageTemplate; saved: MessageTemplateText | null };

export const buildRows = (templates: readonly MessageTemplate[], saved: readonly MessageTemplateText[]): TemplateRow[] => {
  const byKey = new Map(saved.map((s) => [s.key, s]));
  return [...templates].sort((a, b) => a.key.localeCompare(b.key)).map((t) => ({ key: t.key, english: t, saved: byKey.get(t.key) ?? null }));
};

/** A row still shows English: this language has no text for the message. */
export const isMissing = (row: TemplateRow): boolean => row.saved === null;

export const filterRows = (rows: readonly TemplateRow[], { search, onlyMissing }: { search: string; onlyMissing: boolean }): TemplateRow[] => {
  const q = search.trim().toLowerCase();
  return rows.filter((r) => (!onlyMissing || isMissing(r)) && (q === '' || [r.key, r.english.titleEn, r.english.bodyEn, r.saved?.title ?? '', r.saved?.body ?? ''].some((s) => s.toLowerCase().includes(q))));
};

/** The {values} in a text, sorted, one per name. */
export const valuesOf = (text: string): string[] => [...new Set([...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]!))].sort();

const MAX_TITLE = 120;
const MAX_BODY = 300;

/** Why a text may not be saved, or null. A language must keep exactly the {values} of the English message, or a value would be lost or left showing. The database checks the length again. */
export const textProblem = (english: Pick<MessageTemplate, 'titleEn' | 'bodyEn'>, title: string, body: string): string | null => {
  if (title.trim() === '') return 'Write the title first.';
  if (title.trim().length > MAX_TITLE) return `The title can have at most ${MAX_TITLE} characters.`;
  if (body.trim().length > MAX_BODY) return `The text can have at most ${MAX_BODY} characters.`;
  return valuesOf(`${title} ${body}`).join(',') === valuesOf(`${english.titleEn} ${english.bodyEn}`).join(',') ? null : 'Keep the {values} exactly as in the English message.';
};

/** Why an English message may not be saved, or null. Its {values} may not change: the places that send it fill exactly these. */
export const englishProblem = (original: Pick<MessageTemplate, 'titleEn' | 'bodyEn'>, title: string, body: string): string | null => {
  if (title.trim() === '') return 'Write the title first.';
  if (title.trim().length > MAX_TITLE) return `The title can have at most ${MAX_TITLE} characters.`;
  if (body.trim().length > MAX_BODY) return `The text can have at most ${MAX_BODY} characters.`;
  return valuesOf(`${title} ${body}`).join(',') === valuesOf(`${original.titleEn} ${original.bodyEn}`).join(',') ? null : 'Keep the {values} exactly as they are: the app fills them in.';
};
