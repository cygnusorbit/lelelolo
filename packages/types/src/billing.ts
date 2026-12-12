import { z } from 'zod';
import { formatBaht } from './orderView';

/** What a provider sees about their own plan. `canBuy` is true only when the Master switched billing on and Pro is not free for everyone. */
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
});
export type BillingSettings = z.infer<typeof BillingSettingsSchema>;

/** "฿299" style for baht, "299.00 USD" for any other currency. The price is kept in minor units (satang, cents). */
export const formatPlanPrice = (minor: number, currency: string): string =>
  currency === 'THB' ? formatBaht(minor) : `${(minor / 100).toFixed(2)} ${currency}`;

/** "299" or "299.50" typed by the Master to minor units; null when it is not a positive amount with at most two decimals. */
export const parsePriceInput = (text: string): number | null => {
  const clean = text.trim().replace(',', '.');
  if (!/^\d{1,7}(\.\d{1,2})?$/.test(clean)) return null;
  const minor = Math.round(Number(clean) * 100);
  return minor > 0 ? minor : null;
};
export const priceInputText = (minor: number | null): string => (minor === null ? '' : (minor % 100 === 0 ? String(minor / 100) : (minor / 100).toFixed(2)));
