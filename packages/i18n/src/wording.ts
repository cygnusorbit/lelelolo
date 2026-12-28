import { en } from './messages/en';
import type { KeyValueStorage } from './storage';

/** Where the apps get the wording of languages beyond the bundled English and Thai (the app_texts table; see packages/supabase appWordingSource). */
export type WordingSource = {
  /** Changes whenever any text of the language changes. null when it cannot be read (offline). */
  version: (language: string) => Promise<string | null>;
  /** Every text of the language, or null when it cannot be read. */
  texts: (language: string) => Promise<Record<string, string> | null>;
};

const PLACEHOLDER = /\{\{\s*([A-Za-z0-9_.]+)\s*\}\}/g;

/** The names inside {{ }} of a text, sorted, each once. A translation must keep exactly the placeholders of its English text. */
export const placeholdersOf = (text: string): string[] => [...new Set([...text.matchAll(PLACEHOLDER)].map((m) => m[1]!))].sort();

export const placeholdersMatch = (english: string, translated: string): boolean => {
  const a = placeholdersOf(english);
  const b = placeholdersOf(translated);
  return a.length === b.length && a.every((name, i) => name === b[i]);
};

const hasKey = (key: string): boolean => Object.prototype.hasOwnProperty.call(en, key);

/** Keeps only texts for keys the app knows, written as text, with the placeholders of the English text. Anything else would break a screen, so it is dropped (English shows instead). */
export const usableWording = (raw: unknown): Record<string, string> => {
  const out: Record<string, string> = {};
  if (raw === null || typeof raw !== 'object') return out;
  for (const [key, value] of Object.entries(raw as Record<string, unknown>)) {
    if (!hasKey(key) || typeof value !== 'string' || value.trim() === '') continue;
    if (!placeholdersMatch((en as Record<string, string>)[key]!, value)) continue;
    out[key] = value;
  }
  return out;
};

export const wordingStorageKey = (language: string): string => `lelelolo.wording.${language}`;

type Cached = { version: string; texts: Record<string, string> };

export const loadCachedWording = async (storage: KeyValueStorage, language: string): Promise<Cached | null> => {
  try {
    const raw = await storage.getItem(wordingStorageKey(language));
    if (raw === null) return null;
    const parsed = JSON.parse(raw) as { version?: unknown; texts?: unknown };
    return typeof parsed.version === 'string' ? { version: parsed.version, texts: usableWording(parsed.texts) } : null;
  } catch { return null; }
};

/**
 * Brings the wording of one language into the app: the saved copy first (so it works offline and starts at once), then the server's copy when its version changed.
 * Never throws: when anything fails the app keeps what it has (English for every missing key).
 */
export const syncWording = async ({ storage, source, language, apply, cancelled }: { storage: KeyValueStorage; source: WordingSource; language: string; apply: (texts: Record<string, string>) => void; cancelled: () => boolean }): Promise<void> => {
  if (language === 'en') return;
  try {
    const cached = await loadCachedWording(storage, language);
    if (cancelled()) return;
    if (cached) apply(cached.texts);
    const version = await source.version(language);
    if (version === null || cancelled() || cached?.version === version) return;
    const fetched = await source.texts(language);
    if (fetched === null || cancelled()) return;
    const texts = usableWording(fetched);
    try { await storage.setItem(wordingStorageKey(language), JSON.stringify({ version, texts })); } catch { /* fetched again next start */ }
    apply(texts);
  } catch { /* keep what the app has */ }
};
