import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { failed, ok, unexpected, type ApiResult } from './result';

const TextRowSchema = z.object({ key: z.string(), text_value: z.string() });
const AdminRowSchema = z.object({ key: z.string(), text_value: z.string(), source: z.enum(['typed', 'machine']) });

/** One saved text of the app wording, with who wrote it: a person (typed) or the translation service (machine). */
export type AppWordingText = { key: string; text: string; source: 'typed' | 'machine' };

/** What the apps read: the version and the texts of one language. Both fail quietly (null), because the apps keep English wording then. Give it to I18nProvider as `wording`. */
export const appWordingSource = (client: SupabaseClient) => ({
  async version(language: string): Promise<string | null> {
    const { data, error } = await client.rpc('app_texts_version', { p_language: language });
    return error || typeof data !== 'string' ? null : data;
  },
  async texts(language: string): Promise<Record<string, string> | null> {
    const { data, error } = await client.rpc('app_texts_for', { p_language: language });
    const parsed = z.array(TextRowSchema).safeParse(data);
    if (error || !parsed.success) return null;
    return Object.fromEntries(parsed.data.map((r) => [r.key, r.text_value]));
  },
});

/** The Master's side (website: Admin, App wording). The database says who may do this; the translate function checks the Master again. */
export const createAppWordingApi = (client: SupabaseClient) => ({
  async list(language: string): Promise<ApiResult<AppWordingText[]>> {
    const { data, error } = await client.from('app_texts').select('key, text_value, source').eq('language_code', language).order('key');
    if (error) return failed(error);
    const parsed = z.array(AdminRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map((r) => ({ key: r.key, text: r.text_value, source: r.source }))) : unexpected();
  },
  /** true when written; false when a machine text was not allowed to replace a typed one. */
  async save(key: string, language: string, text: string, source: 'typed' | 'machine' = 'typed'): Promise<ApiResult<boolean>> {
    const { data, error } = await client.rpc('save_app_text', { p_key: key, p_language: language, p_text: text, p_source: source });
    if (error) return failed(error);
    return typeof data === 'boolean' ? ok(data) : unexpected();
  },
  async remove(key: string, language: string): Promise<ApiResult<boolean>> {
    const { data, error } = await client.rpc('delete_app_text', { p_key: key, p_language: language });
    if (error) return failed(error);
    return typeof data === 'boolean' ? ok(data) : unexpected();
  },
  /** One translation per item, same order; null for an item the service could not give or whose placeholders did not survive. At most APP_WORDING_BATCH items. */
  async translate(items: readonly { key: string; text: string }[], target: string): Promise<ApiResult<(string | null)[]>> {
    const { data, error } = await client.functions.invoke('translate-app-wording', { body: { items, target } });
    if (error) return failed({ message: 'translation is not available' });
    const parsed = z.object({ translations: z.array(z.string().nullable()) }).safeParse(data);
    return parsed.success && parsed.data.translations.length === items.length ? ok(parsed.data.translations) : unexpected();
  },
});
export type AppWordingApi = ReturnType<typeof createAppWordingApi>;

/** How many texts one translate call takes (the function allows the same). */
export const APP_WORDING_BATCH = 20;
