import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createAffiliateApi } from './affiliate';

const fake = (data: unknown, error: { message: string } | null = null) => {
  const spy = vi.fn();
  const client = { rpc: (n: string, a?: unknown) => { spy(n, a); return Promise.resolve({ data, error }); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('affiliate api', () => {
  it('reads "not an affiliate yet" and a full summary; refuses a malformed one', async () => {
    expect(await createAffiliateApi(fake({ status: 'none' }).client).summary()).toEqual({ ok: true, data: { status: 'none' } });
    const full = {
      status: 'approved', code: 'AB12CD34', link: null, own_rate_bps: 0, providers: 1, franchises: 0, pending_minor: 0, approved_minor: 500, paid_minor: 0,
      refund_window_days: 14, has_payout_details: true, payout_method: 'promptpay', payouts: [],
    };
    const r = await createAffiliateApi(fake(full).client).summary();
    expect(r.ok && r.data).toMatchObject({ status: 'approved', approvedMinor: 500, hasPayoutDetails: true });
    expect((await createAffiliateApi(fake({ status: 'approved' }).client).summary()).ok).toBe(false);
  });
  it('sends payout details with no bank name for PromptPay and the bank name for a bank account', async () => {
    const { client, spy } = fake(null);
    const api = createAffiliateApi(client);
    await api.savePayoutDetails({ method: 'promptpay', accountName: 'Somchai', accountNumber: '0812345678', bankName: 'ignored', taxId: '' });
    expect(spy).toHaveBeenLastCalledWith('set_my_payout_details', { p_method: 'promptpay', p_account_name: 'Somchai', p_account_number: '0812345678', p_bank_name: null, p_tax_id: null });
    await api.savePayoutDetails({ method: 'bank', accountName: 'Somchai', accountNumber: '123-4-56789-0', bankName: 'KBank', taxId: '1234567890123' });
    expect(spy).toHaveBeenLastCalledWith('set_my_payout_details', { p_method: 'bank', p_account_name: 'Somchai', p_account_number: '123-4-56789-0', p_bank_name: 'KBank', p_tax_id: '1234567890123' });
  });
  it('reads the code a provider used, and turns database refusals into plain words', async () => {
    expect(await createAffiliateApi(fake(null).client).myReferralCode()).toEqual({ ok: true, data: null });
    expect(await createAffiliateApi(fake('AB12CD34').client).myReferralCode()).toEqual({ ok: true, data: 'AB12CD34' });
    const bad = await createAffiliateApi(fake(null, { message: 'you already used a code' }).client).useCode('AB12CD34');
    expect(bad.ok).toBe(false);
  });
});
