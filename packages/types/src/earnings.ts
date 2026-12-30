import { z } from 'zod';
import { MoneyTotalsSchema, type MoneyTotals } from './money';

/** Vendor earnings, customers and the Pro plan (Phase 22). Money is in minor units, one total per currency; the daily chart is in the shop's currency. */
const TotalsSchema = z.object({ jobs: z.number().int(), amounts: MoneyTotalsSchema });
export const EarningsRowSchema = z.object({
  today: TotalsSchema, week: TotalsSchema, month: TotalsSchema, total: TotalsSchema,
  cancelled_month: z.number().int(), currency: z.string().length(3), pro: z.boolean(), visits_month: z.number().int(),
  days: z.array(z.object({ day: z.string(), jobs: z.number().int(), amount_minor: z.number().int(), visits: z.number().int() })),
  best_sellers: z.array(z.object({ title: z.string(), quantity: z.number().int(), amounts: MoneyTotalsSchema })),
});
export type Earnings = z.infer<typeof EarningsRowSchema>;

/** Bar heights from 0 to 1 for a daily series, tallest = 1. A quiet period (all zeros) gives all zeros, never a divide by zero. */
export const barHeights = (values: readonly number[]): number[] => {
  const top = Math.max(0, ...values);
  return values.map((v) => (top <= 0 || v <= 0 ? 0 : v / top));
};

export const CustomerRowSchema = z.object({
  customer_id: z.string(), name: z.string(), jobs: z.number().int(), spent: MoneyTotalsSchema, last_order_at: z.string(),
  last_reminder_at: z.string().nullable(), can_remind: z.boolean(),
});
export type CustomerRow = z.infer<typeof CustomerRowSchema>;
export type CustomerView = { id: string; name: string; jobs: number; spent: MoneyTotals; lastOrderMs: number; canRemind: boolean };
export const toCustomerView = (r: CustomerRow): CustomerView => ({ id: r.customer_id, name: r.name, jobs: r.jobs, spent: r.spent, lastOrderMs: Date.parse(r.last_order_at), canRemind: r.can_remind });

/** Whole days between two moments, never negative. */
export const daysAgo = (thenMs: number, nowMs: number): number => Math.max(0, Math.floor((nowMs - thenMs) / 86_400_000));

export const HEX_COLOUR = /^#[0-9a-fA-F]{6}$/;
export const isHexColour = (value: string): boolean => HEX_COLOUR.test(value);
/** The palette box on the Master page: colours separated by spaces, commas or new lines, lower-cased, repeats dropped. */
export const parsePalette = (text: string): { ok: true; colours: string[] } | { ok: false } => {
  const colours: string[] = [];
  for (const raw of text.split(/[\s,]+/)) {
    const c = raw.trim().toLowerCase();
    if (c === '') continue;
    if (!isHexColour(c)) return { ok: false };
    if (!colours.includes(c)) colours.push(c);
  }
  return colours.length >= 1 && colours.length <= 12 ? { ok: true, colours } : { ok: false };
};

export const MyProSchema = z.object({
  pro: z.boolean(), everyone_pro: z.boolean(), pro_until: z.string().nullable(), theme_color: z.string().nullable(), palette: z.array(z.string()),
});
export type MyPro = { pro: boolean; everyoneFree: boolean; untilMs: number | null; themeColor: string | null; palette: string[] };
export const toMyPro = (r: z.infer<typeof MyProSchema>): MyPro => ({ pro: r.pro, everyoneFree: r.everyone_pro, untilMs: r.pro_until === null ? null : Date.parse(r.pro_until), themeColor: r.theme_color, palette: r.palette });

export const BoostSchema = z.object({ percent: z.number().int(), vendor_ids: z.array(z.string()) });
export const ProRosterSchema = z.array(z.object({ id: z.string(), shop_name: z.string(), pro_until: z.string().nullable(), pro: z.boolean() }));
export const ProSettingsRowSchema = z.object({ everyone_pro: z.boolean(), boost_percent: z.number().int(), palette: z.array(z.string()) });

/** A readable text colour (black or white) for a coloured background, by WCAG contrast. Falls back to white on a bad value. */
export const readableOn = (hex: string): '#000000' | '#ffffff' => {
  if (!isHexColour(hex)) return '#ffffff';
  const lin = (i: number): number => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
  const lum = 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  return lum > 0.179 ? '#000000' : '#ffffff';
};
