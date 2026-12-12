import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { BetaInfoSchema, toBetaInfo, type BetaInfo } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** The beta: the label and end date everyone sees, and whether this provider is a Founding vendor. The Master's settings are on the website. */
export const createBetaApi = (client: SupabaseClient, getUserId: () => string | null) => ({
  async info(): Promise<ApiResult<BetaInfo>> {
    const { data, error } = await client.rpc('beta_info');
    if (error) return failed(error);
    const parsed = BetaInfoSchema.safeParse(data);
    return parsed.success ? ok(toBetaInfo(parsed.data)) : unexpected();
  },
  /** Is the signed-in provider a Founding vendor? False for anyone else. */
  async amFounding(): Promise<ApiResult<boolean>> {
    const id = getUserId();
    if (!id) return ok(false);
    const { data, error } = await client.from('vendors').select('founding_at').eq('id', id).maybeSingle();
    if (error) return failed(error);
    const parsed = z.object({ founding_at: z.string().nullable() }).nullable().safeParse(data);
    return parsed.success ? ok(parsed.data?.founding_at != null) : unexpected();
  },
});
export type BetaApi = ReturnType<typeof createBetaApi>;
