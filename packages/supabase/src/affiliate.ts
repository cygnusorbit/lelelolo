import type { SupabaseClient } from '@supabase/supabase-js';
import { AffiliateSummarySchema, toAffiliateSummary, type AffiliateSummary, type PayoutDetailsDraft } from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** The affiliate program (migration 0021). Everything writes through database functions. */
export const createAffiliateApi = (client: SupabaseClient) => ({
  async summary(): Promise<ApiResult<AffiliateSummary>> {
    const { data, error } = await client.rpc('my_affiliate');
    if (error) return failed(error);
    const parsed = AffiliateSummarySchema.safeParse(data);
    return parsed.success ? ok(toAffiliateSummary(parsed.data)) : unexpected();
  },
  /** Apply (or get the same code back). The code works once the Master approves. */
  async apply(): Promise<ApiResult<string>> {
    const { data, error } = await client.rpc('apply_affiliate');
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  },
  /** Providers, before their shop is approved: link themselves to an affiliate. */
  async useCode(code: string): Promise<ApiResult<null>> {
    const { error } = await client.rpc('use_referral_code', { p_code: code });
    return error ? failed(error) : ok(null);
  },
  /** The code this provider signed up with, or null. */
  async myReferralCode(): Promise<ApiResult<string | null>> {
    const { data, error } = await client.rpc('my_referral_code');
    if (error) return failed(error);
    return data === null || typeof data === 'string' ? ok(data) : unexpected();
  },
  async savePayoutDetails(d: PayoutDetailsDraft): Promise<ApiResult<null>> {
    const { error } = await client.rpc('set_my_payout_details', {
      p_method: d.method, p_account_name: d.accountName, p_account_number: d.accountNumber, p_bank_name: d.method === 'bank' ? d.bankName : null, p_tax_id: d.taxId || null,
    });
    return error ? failed(error) : ok(null);
  },
});
export type AffiliateApi = ReturnType<typeof createAffiliateApi>;
