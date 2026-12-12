import { z } from 'zod';
import { labelMap } from '@lelelolo/i18n';

export const fulfilments = ['at_my_place', 'pickup', 'delivery'] as const;
export type Fulfilment = (typeof fulfilments)[number];
export const fulfilLabel: Readonly<Record<Fulfilment, string>> = labelMap({ at_my_place: 'shop.fulfil.at_my_place', pickup: 'shop.fulfil.pickup', delivery: 'shop.fulfil.delivery' });

// ----- Rows and views -----
export const SectionRowSchema = z.object({ id: z.string().uuid(), title: z.string(), sort: z.number().int() });
export type SectionView = { id: string; title: string; sort: number };
export const toSectionView = (r: z.infer<typeof SectionRowSchema>): SectionView => ({ id: r.id, title: r.title, sort: r.sort });

export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), duration_minutes: z.number().int().nullable().optional(),
  section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),
});
export type OfferFront = { id: string; title: string; priceMinor: number; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
export const isSoldOut = (available: boolean, stock: number | null): boolean => !available || (stock !== null && stock <= 0);
export const toOfferFront = (r: z.infer<typeof OfferFrontRowSchema>): OfferFront => {
  const stock = r.stock ?? null;
  const available = r.available ?? true;
  return { id: r.id, title: r.title, priceMinor: r.price_minor, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock) };
};

/** Offers in the order of the shop's sections; items without a section come last. */
export const sortBySection = <T extends { sectionId: string | null; title: string }>(offers: readonly T[], sections: readonly SectionView[]): T[] => {
  const rank = (id: string | null): number => { const i = sections.findIndex((s) => s.id === id); return i === -1 ? sections.length : i; };
  return [...offers].sort((a, b) => rank(a.sectionId) - rank(b.sectionId) || a.title.localeCompare(b.title));
};

export const CouponRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), percent_off: z.number().int().nullable(), amount_off_minor: z.number().int().nullable(),
  min_total_minor: z.number().int(), max_uses: z.number().int().nullable(), used_count: z.number().int(), expires_at: z.string().nullable(), active: z.boolean(),
});
export type CouponView = { id: string; code: string; percentOff: number | null; amountOffMinor: number | null; minTotalMinor: number; maxUses: number | null; usedCount: number; expiresAtMs: number | null; active: boolean };
export const toCouponView = (r: z.infer<typeof CouponRowSchema>): CouponView => ({
  id: r.id, code: r.code, percentOff: r.percent_off, amountOffMinor: r.amount_off_minor, minTotalMinor: r.min_total_minor,
  maxUses: r.max_uses, usedCount: r.used_count, expiresAtMs: r.expires_at === null ? null : Date.parse(r.expires_at), active: r.active,
});

export type CouponDraft = { code: string; kind: 'percent' | 'amount'; value: string; minTotalBaht: string; maxUses: string };
export const emptyCouponDraft: CouponDraft = { code: '', kind: 'percent', value: '', minTotalBaht: '', maxUses: '' };
/** Key of the problem with a coupon form, or null when it can be saved. */
export const couponProblem = (d: CouponDraft): 'shop.err.couponCode' | 'shop.err.couponValue' | 'shop.err.couponMin' | 'shop.err.couponUses' | null => {
  if (!/^[A-Za-z0-9]{3,16}$/.test(d.code.trim())) return 'shop.err.couponCode';
  const n = Number(d.value);
  if (!Number.isInteger(n) || n <= 0 || (d.kind === 'percent' && n > 90)) return 'shop.err.couponValue';
  if (d.minTotalBaht.trim() !== '' && !(Number.isInteger(Number(d.minTotalBaht)) && Number(d.minTotalBaht) >= 0)) return 'shop.err.couponMin';
  if (d.maxUses.trim() !== '' && !(Number.isInteger(Number(d.maxUses)) && Number(d.maxUses) > 0)) return 'shop.err.couponUses';
  return null;
};

/** The public shop page (what anyone on the web may see). */
export const PublicShopSchema = z.object({
  id: z.string().uuid(), shop_name: z.string(), description: z.string().nullable(), address: z.string().nullable(), comes_to_you: z.boolean(), online: z.boolean(),
  schedule: z.array(z.object({ weekday: z.number().int(), start: z.string(), end: z.string() })),
  profile_photo_path: z.string().nullable(),
  logo_path: z.string().nullable().optional(), banner_path: z.string().nullable().optional(), verified: z.boolean().optional(), founding: z.boolean().optional(), theme_color: z.string().nullable().optional(),
  rating: z.object({ average: z.number().nullable(), count: z.number().int() }).nullable(),
  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), section_id: z.string().uuid().nullable(), sold_out: z.boolean() })),
});
export type PublicShop = z.infer<typeof PublicShopSchema>;
