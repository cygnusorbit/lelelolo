import { describe, expect, it } from 'vitest';
import { affiliateShareText, emptyPayoutDetails, payoutDetailsProblem, toAffiliateSummary } from './affiliate';

describe('affiliate helpers', () => {
  it('maps the summary, including "not an affiliate yet"', () => {
    expect(toAffiliateSummary({ status: 'none' })).toEqual({ status: 'none' });
    expect(toAffiliateSummary({
      status: 'approved', code: 'AB12CD34', link: 'https://lelelolo.app/a/AB12CD34', own_rate_bps: 1000, providers: 2, franchises: 0,
      pending_minor: 100, approved_minor: 200, paid_minor: 300, refund_window_days: 14, has_payout_details: false, payout_method: null,
      payouts: [{ period: '2026-12', gross_minor: 1000, withholding_minor: 30, net_minor: 970, status: 'due', paid_at: null }],
    })).toMatchObject({ status: 'approved', providers: 2, approvedMinor: 200, payouts: [{ period: '2026-12', netMinor: 970, status: 'due' }] });
  });
  it('shares the code, with the link when there is one', () => {
    expect(affiliateShareText('AB12CD34', null, 'Use my code')).toBe('Use my code AB12CD34');
    expect(affiliateShareText('AB12CD34', 'https://x.app/a/AB12CD34', 'Use my code')).toBe('Use my code AB12CD34\nhttps://x.app/a/AB12CD34');
  });
  it('checks payout details like the database', () => {
    expect(payoutDetailsProblem(emptyPayoutDetails)).toBe('name');
    expect(payoutDetailsProblem({ ...emptyPayoutDetails, accountName: 'Somchai', accountNumber: '081 234 5678' })).toBeNull();
    expect(payoutDetailsProblem({ ...emptyPayoutDetails, accountName: 'Somchai', accountNumber: '12' })).toBe('number');
    expect(payoutDetailsProblem({ ...emptyPayoutDetails, method: 'bank', accountName: 'Somchai', accountNumber: '123-4-56789-0' })).toBe('bank');
    expect(payoutDetailsProblem({ ...emptyPayoutDetails, accountName: 'Somchai', accountNumber: '0812345678', taxId: '123' })).toBe('taxId');
  });
});
