import { z } from 'zod';

/** Coin vouchers (migration 0054) and Ways to earn (0055). */
export const VoucherRowSchema = z.object({
  id: z.string().uuid(), vendor_id: z.string().uuid(), title: z.string(), coin_price: z.number().int(), stock: z.number().int().nullable(),
  per_customer_limit: z.number().int(), valid_days: z.number().int(), ends_at: z.string().nullable(), active: z.boolean(),
  vendors: z.object({ shop_name: z.string() }).nullable().optional(),
});
export type VoucherView = { id: string; vendorId: string; shopName: string; title: string; coinPrice: number; stock: number | null; perCustomerLimit: number; validDays: number; endsAtMs: number | null; active: boolean };
export const toVoucherView = (r: z.infer<typeof VoucherRowSchema>): VoucherView => ({
  id: r.id, vendorId: r.vendor_id, shopName: r.vendors?.shop_name ?? '', title: r.title, coinPrice: r.coin_price, stock: r.stock,
  perCustomerLimit: r.per_customer_limit, validDays: r.valid_days, endsAtMs: r.ends_at === null ? null : Date.parse(r.ends_at), active: r.active,
});

export const ClaimRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), status: z.enum(['active', 'redeemed']), coin_price: z.number().int(), expires_at: z.string(), redeemed_at: z.string().nullable(),
  vouchers: z.object({ title: z.string(), vendors: z.object({ shop_name: z.string() }).nullable().optional() }).nullable(),
});
export type ClaimView = { id: string; code: string; status: 'active' | 'redeemed' | 'expired'; coinPrice: number; expiresAtMs: number; title: string; shopName: string };
/** A claim past its end date that was never used shows as expired. */
export const toClaimView = (r: z.infer<typeof ClaimRowSchema>, nowMs: number): ClaimView => {
  const expiresAtMs = Date.parse(r.expires_at);
  return { id: r.id, code: r.code, status: r.status === 'active' && expiresAtMs <= nowMs ? 'expired' : r.status, coinPrice: r.coin_price, expiresAtMs, title: r.vouchers?.title ?? '', shopName: r.vouchers?.vendors?.shop_name ?? '' };
};

export const WayRowSchema = z.object({ action: z.string(), coins: z.number().int(), xp: z.number().int(), once_per_user: z.boolean(), daily_cap: z.number().int().nullable(), hold_days: z.number().int() });
export type WayToEarn = { action: string; coins: number; xp: number; oncePerUser: boolean; dailyCap: number | null; holdDays: number };
export const toWayToEarn = (r: z.infer<typeof WayRowSchema>): WayToEarn => ({ action: r.action, coins: r.coins, xp: r.xp, oncePerUser: r.once_per_user, dailyCap: r.daily_cap, holdDays: r.hold_days });
/** A readable name for an action code nobody has a translation for: "order_done" becomes "Order done". */
export const humaniseAction = (action: string): string => {
  const words = action.replace(/[_-]+/g, ' ').trim();
  return words === '' ? action : words.charAt(0).toUpperCase() + words.slice(1);
};

/** A voucher code is 10 letters and digits A to F and 0 to 9 (what the QR on the customer's phone holds). */
export const normaliseVoucherCode = (text: string): string => text.trim().toUpperCase();
export const isVoucherCode = (text: string): boolean => /^[0-9A-F]{10}$/.test(normaliseVoucherCode(text));

export type VoucherDraft = { id: string | null; title: string; coinPrice: string; stock: string; validDays: string; active: boolean };
export const emptyVoucherDraft: VoucherDraft = { id: null, title: '', coinPrice: '', stock: '', validDays: '30', active: true };
/** Whole numbers only. Returns null when the text is not one. */
export const wholeNumber = (text: string): number | null => (/^\d{1,6}$/.test(text.trim()) ? Number(text.trim()) : null);
/** What is wrong with a voucher form, as a translation key, or null when it is fine. */
export const voucherProblem = (d: VoucherDraft): 'voucher.err.title' | 'voucher.err.price' | 'voucher.err.stock' | 'voucher.err.days' | null => {
  if (d.title.trim() === '' || d.title.trim().length > 80) return 'voucher.err.title';
  const price = wholeNumber(d.coinPrice);
  if (price === null || price < 1 || price > 100000) return 'voucher.err.price';
  if (d.stock.trim() !== '' && wholeNumber(d.stock) === null) return 'voucher.err.stock';
  const days = wholeNumber(d.validDays);
  if (days === null || days < 1 || days > 365) return 'voucher.err.days';
  return null;
};
