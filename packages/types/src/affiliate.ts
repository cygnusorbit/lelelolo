import { z } from 'zod';

/** my_affiliate() (migration 0021): the person's affiliate status, code, share link and earnings. */
export const AffiliateSummarySchema = z.union([
  z.object({ status: z.literal('none') }),
  z.object({
    status: z.enum(['waiting', 'approved']), code: z.string(), link: z.string().nullable(), own_rate_bps: z.number().int(),
    providers: z.number().int(), franchises: z.number().int(),
    pending_minor: z.number().int(), approved_minor: z.number().int(), paid_minor: z.number().int(), refund_window_days: z.number().int(),
    has_payout_details: z.boolean(), payout_method: z.enum(['promptpay', 'bank']).nullable(),
    payouts: z.array(z.object({ period: z.string(), gross_minor: z.number().int(), withholding_minor: z.number().int(), net_minor: z.number().int(), status: z.enum(['due', 'paid']), paid_at: z.string().nullable() })),
  }),
]);
export type AffiliatePayout = { period: string; grossMinor: number; withholdingMinor: number; netMinor: number; status: 'due' | 'paid' };
export type AffiliateSummary =
  | { status: 'none' }
  | {
    status: 'waiting' | 'approved'; code: string; link: string | null; providers: number; franchises: number;
    pendingMinor: number; approvedMinor: number; paidMinor: number; refundWindowDays: number; hasPayoutDetails: boolean; payouts: AffiliatePayout[];
  };
export const toAffiliateSummary = (r: z.infer<typeof AffiliateSummarySchema>): AffiliateSummary =>
  r.status === 'none' ? { status: 'none' } : {
    status: r.status, code: r.code, link: r.link, providers: r.providers, franchises: r.franchises,
    pendingMinor: r.pending_minor, approvedMinor: r.approved_minor, paidMinor: r.paid_minor, refundWindowDays: r.refund_window_days, hasPayoutDetails: r.has_payout_details,
    payouts: r.payouts.map((p) => ({ period: p.period, grossMinor: p.gross_minor, withholdingMinor: p.withholding_minor, netMinor: p.net_minor, status: p.status })),
  };

/** The text an affiliate shares: the code, and the link when the Master has set the website address. */
export const affiliateShareText = (code: string, link: string | null, intro: string): string => (link ? `${intro} ${code}\n${link}` : `${intro} ${code}`);

export type PayoutMethod = 'promptpay' | 'bank';
export type PayoutDetailsDraft = { method: PayoutMethod; accountName: string; accountNumber: string; bankName: string; taxId: string };
export const emptyPayoutDetails: PayoutDetailsDraft = { method: 'promptpay', accountName: '', accountNumber: '', bankName: '', taxId: '' };
export type PayoutDetailsProblem = 'name' | 'number' | 'bank' | 'taxId';
/** Same checks as affiliate_payout_details in 0021, so the person sees what is wrong before sending. */
export const payoutDetailsProblem = (d: PayoutDetailsDraft): PayoutDetailsProblem | null => {
  const name = d.accountName.trim();
  if (name.length < 2 || name.length > 100) return 'name';
  if (!/^[0-9-]{9,30}$/.test(d.accountNumber.replace(/\s/g, ''))) return 'number';
  if (d.method === 'bank' && d.bankName.trim().length < 2) return 'bank';
  const tax = d.taxId.replace(/[^0-9]/g, '');
  if (tax !== '' && tax.length !== 13) return 'taxId';
  return null;
};
