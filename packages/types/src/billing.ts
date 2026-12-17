import { z } from 'zod';
import { activeCurrency } from './countrySettings';
import { currencyDigits, formatMoney } from './money';

/** What a vendor sees about their own plan. `canBuy` is true only when the Master switched billing on and Pro is not free for everyone. */
export const MyBillingSchema = z.object({
  can_buy: z.boolean(), pro: z.boolean(), everyone_pro: z.boolean(), pro_until: z.string().nullable(), price_minor: z.number().nullable(), currency: z.string(),
  status: z.string().nullable(), cancel_at_period_end: z.boolean(), has_subscription: z.boolean(),
});
export type MyBilling = { canBuy: boolean; pro: boolean; everyonePro: boolean; proUntil: string | null; priceMinor: number | null; currency: string; status: string | null; cancelAtPeriodEnd: boolean; hasSubscription: boolean };
export const toMyBilling = (r: z.infer<typeof MyBillingSchema>): MyBilling => ({
  canBuy: r.can_buy, pro: r.pro, everyonePro: r.everyone_pro, proUntil: r.pro_until, priceMinor: r.price_minor, currency: r.currency, status: r.status,
  cancelAtPeriodEnd: r.cancel_at_period_end, hasSubscription: r.has_subscription,
});

/** The Master's billing settings, with the count of people paying now. */
export const BillingSettingsSchema = z.object({
  billing_on: z.boolean(), pro_price_minor: z.number().nullable(), currency: z.string(), stripe_price_id: z.string().nullable(), fee_plan_id: z.string().nullable(),
  everyone_pro: z.boolean(), active_subscribers: z.number(),
  std_price_minor: z.number().nullable(), std_price_id: z.string().nullable(), wl_price_minor: z.number().nullable(), wl_price_id: z.string().nullable(),
  franchise_subscribers: z.number(),
});
export type BillingSettings = z.infer<typeof BillingSettingsSchema>;

/** What franchise staff see about their franchise's plan. `canBuy` is true only when billing is on, a price is set for the plan and nothing is paid yet. */
export const MyFranchiseBillingSchema = z.object({
  plan: z.enum(['standard', 'white_label']), franchise: z.string(), can_buy: z.boolean(), price_minor: z.number().nullable(), currency: z.string(),
  status: z.string().nullable(), cancel_at_period_end: z.boolean(), paid_until: z.string().nullable(), has_subscription: z.boolean(),
  unpaid_stage: z.number().int().min(0).max(4).default(0), unpaid_days: z.number().nullable().default(null),
  warn_days: z.number().default(7), limit_days: z.number().default(14), block_days: z.number().default(30),
});
export type MyFranchiseBilling = z.infer<typeof MyFranchiseBillingSchema>;

/** What franchise staff are told about an overdue plan payment. Stage 0 says nothing; customers, orders and vendors are never affected at any stage. */
export const describeUnpaidStage = (m: Pick<MyFranchiseBilling, 'unpaid_stage' | 'limit_days' | 'block_days'>): string | null => {
  switch (m.unpaid_stage) {
    case 1: return 'Your last plan payment did not go through. Please update your card; Stripe will try again.';
    case 2: return `Your plan payment is overdue. After ${m.limit_days} days your own branding and invitation campaigns pause.`;
    case 3: return `Your own branding and invitation campaigns are paused until the plan is paid. After ${m.block_days} days approving new vendors pauses too. Customers, orders and vendors are not affected.`;
    case 4: return 'Approving new vendors, your own branding and invitation campaigns are paused until the plan is paid. Customers, orders and existing vendors are not affected.';
    default: return null;
  }
};

/** The Master's list of franchises with an unpaid plan, and the rule that drives the ladder. */
export const UnpaidFranchisesSchema = z.object({
  enabled: z.boolean(), warn_days: z.number(), limit_days: z.number(), block_days: z.number(),
  rows: z.array(z.object({
    franchise_id: z.string(), name: z.string(), plan: z.enum(['standard', 'white_label']), days: z.number(), stage: z.number().int().min(0).max(4),
    amount_minor: z.number(), currency: z.string(), attempts: z.number(), excused: z.boolean(), note: z.string().nullable(),
  })),
});
export type UnpaidFranchises = z.infer<typeof UnpaidFranchisesSchema>;

/** A valid set of day counts: each step later than the one before, none beyond a year. */
export const unpaidRuleValid = (warn: number, limit: number, block: number): boolean =>
  [warn, limit, block].every(Number.isInteger) && warn >= 1 && warn < limit && limit < block && block <= 365;

/** The Master's billing report: recurring revenue, cash after refunds, open failed payments and the latest payments. */
const ReportLineSchema = z.object({ invoice: z.string(), kind: z.enum(['provider', 'franchise']), who: z.string().nullable(), amount_minor: z.number(), currency: z.string() });
export const BillingReportSchema = z.object({
  currency: z.string(), billing_on: z.boolean(), mrr_minor: z.number(), provider_subscribers: z.number(), standard_franchises: z.number(), white_label_franchises: z.number(),
  cancelling: z.number(), pro_by_hand: z.number(), everyone_pro: z.boolean(), revenue_30d_minor: z.number(), refunded_30d_minor: z.number(),
  failures: z.array(ReportLineSchema.extend({ attempts: z.number(), last_failed_at: z.string() })),
  invoices: z.array(ReportLineSchema.extend({ refunded_minor: z.number(), paid_at: z.string() })),
});
export type BillingReport = z.infer<typeof BillingReportSchema>;
export const refundableMinor = (line: { amount_minor: number; refunded_minor: number }): number => Math.max(0, line.amount_minor - line.refunded_minor);

/** A plan price in its own currency ("฿299", "$9.99"): the sign and the decimals follow the currency. The price is kept in minor units. */
export const formatPlanPrice = (minor: number, currency: string): string => formatMoney(minor, currency);

const planDigits = (currency?: string | null): number => { const code = currency ?? activeCurrency(); return code === null ? 2 : currencyDigits(code); };
/** "299" or "299.50" typed by the Master to minor units; null when it is not a positive amount with no more decimals than the currency has. */
export const parsePriceInput = (text: string, currency?: string | null): number | null => {
  const digits = planDigits(currency);
  const clean = text.trim().replace(',', '.');
  if (!(digits === 0 ? /^\d{1,7}$/ : new RegExp(`^\\d{1,7}(\\.\\d{1,${digits}})?$`)).test(clean)) return null;
  const minor = Math.round(Number(clean) * 10 ** digits);
  return minor > 0 ? minor : null;
};
export const priceInputText = (minor: number | null, currency?: string | null): string => {
  if (minor === null) return '';
  const digits = planDigits(currency);
  const unit = 10 ** digits;
  return minor % unit === 0 ? String(minor / unit) : (minor / unit).toFixed(digits);
};
