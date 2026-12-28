import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { failed, ok, unexpected, type ApiResult } from './result';

const StatusRowSchema = z.object({ service: z.enum(['claude', 'openai']), model: z.string(), key_set: z.boolean(), key_last4: z.string().nullable(), active: z.boolean() });

/** One translation service the Master can use. The key itself is never returned: only whether one is saved and its last 4 letters. */
export type TranslationServiceRow = { service: 'claude' | 'openai'; model: string; keySet: boolean; keyLast4: string | null; active: boolean };

/** The Master's side (website: Admin, Translation service). The database says who may do this; the key is kept encrypted and only the server reads it. */
export const createTranslationServiceApi = (client: SupabaseClient) => ({
  async list(): Promise<ApiResult<TranslationServiceRow[]>> {
    const { data, error } = await client.rpc('translation_status');
    if (error) return failed(error);
    const parsed = z.array(StatusRowSchema).safeParse(data);
    return parsed.success ? ok(parsed.data.map((r) => ({ service: r.service, model: r.model, keySet: r.key_set, keyLast4: r.key_last4, active: r.active }))) : unexpected();
  },
  async saveKey(service: string, key: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('save_translation_key', { p_service: service, p_key: key });
    return error ? failed(error) : ok(null);
  },
  async removeKey(service: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('remove_translation_key', { p_service: service });
    return error ? failed(error) : ok(null);
  },
  /** Makes this service the active one; a model name changes its model. */
  async choose(service: string, model: string | null): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_translation_service', { p_service: service, p_model: model });
    return error ? failed(error) : ok(null);
  },
});
export type TranslationServiceApi = ReturnType<typeof createTranslationServiceApi>;

/** The words on the page for each service. */
export const TRANSLATION_SERVICE_NAMES: Record<TranslationServiceRow['service'], string> = { claude: 'Claude', openai: 'OpenAI' };
