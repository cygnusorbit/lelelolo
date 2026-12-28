import { placeholdersMatch } from '@lelelolo/i18n';
import type { AppWordingText } from '@lelelolo/supabase';

/** One line of the App wording page: an English text of the apps and what the chosen language shows for it. */
export type WordingRow = {
  key: string;
  english: string;
  /** The text typed or machine-written in the table, if any. */
  saved: AppWordingText | null;
  /** The wording the app has built in for this language (only Thai has any). */
  bundled: string | null;
  /** What the app shows now: the table text, else the built-in text, else '' (English shows). */
  current: string;
};

export const buildRows = (english: Readonly<Record<string, string>>, bundled: Readonly<Record<string, string>> | null, saved: readonly AppWordingText[]): WordingRow[] => {
  const byKey = new Map(saved.map((s) => [s.key, s]));
  return Object.keys(english).sort().map((key) => {
    const s = byKey.get(key) ?? null;
    const b = bundled?.[key] ?? null;
    return { key, english: english[key]!, saved: s, bundled: b, current: s?.text ?? b ?? '' };
  });
};

/** A row still shows English: nothing in the table and nothing built in. */
export const isMissing = (row: WordingRow): boolean => row.current === '';

export const filterRows = (rows: readonly WordingRow[], { search, onlyMissing }: { search: string; onlyMissing: boolean }): WordingRow[] => {
  const q = search.trim().toLowerCase();
  return rows.filter((r) => (!onlyMissing || isMissing(r)) && (q === '' || r.key.toLowerCase().includes(q) || r.english.toLowerCase().includes(q) || r.current.toLowerCase().includes(q)));
};

export const batchesOf = <T,>(items: readonly T[], size: number): T[][] => {
  const out: T[][] = [];
  for (let i = 0; i < items.length; i += size) out.push(items.slice(i, i + size));
  return out;
};

/** Why a typed text may not be saved, or null. It must keep exactly the {{placeholders}} of the English text, or a screen would break. */
export const textProblem = (english: string, text: string): string | null => {
  if (text.trim() === '') return 'Write the text first.';
  if (text.length > 500) return 'A text can have at most 500 characters.';
  return placeholdersMatch(english, text) ? null : 'Keep the {{placeholders}} exactly as in the English text.';
};
