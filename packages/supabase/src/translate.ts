import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import type { TranslateTarget } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Translates text that providers typed. The Edge Function keeps each translation, so asking again for the same text costs nothing. Without the service set up it fails and the screens keep the original text. */
export const createTranslateApi = (client: SupabaseClient) => ({
  /** One translation per text, same order; null for a text the service could not give. */
  async translate(texts: readonly string[], target: TranslateTarget): Promise<ApiResult<(string | null)[]>> {
    const { data, error } = await client.functions.invoke('translate-text', { body: { texts, target } });
    if (error) return failed({ message: 'translation is not available' });
    const parsed = z.object({ translations: z.array(z.string().nullable()) }).safeParse(data);
    return parsed.success && parsed.data.translations.length === texts.length ? ok(parsed.data.translations) : unexpected();
  },
});
export type TranslateApi = ReturnType<typeof createTranslateApi>;
