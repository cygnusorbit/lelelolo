import { z } from 'zod';
import { labelMap } from '@lelelolo/i18n';
import { offerPrice } from './offerPrice';
import { DeliveryRowSchema } from './delivery';
import { toItemType, type ItemType } from './domain';
import { OptionRowsSchema, toOptionGroups, type OptionGroup } from './options';

// ----- Offer cards (migration 0074): services on sale near the Customer -----
export const OfferCardRowSchema = z.object({
  offer_id: z.string().uuid(), vendor_id: z.string().uuid(), category_id: z.string().uuid().nullable().optional(), shop_name: z.string().nullable().optional(), title: z.string(),
  price_minor: z.number().int(), currency: z.string().length(3).nullable().optional(), discount_price_minor: z.number().int(), discount_ends_on: z.string().nullable().optional(),
  photo_path: z.string().nullable().optional(), discount_percent: z.number().int().nullable().optional(), distance_m: z.number().nullable().optional(),
});
/** priceMinor is the Normal price, payMinor the live Discount price. */
export type OfferCard = { offerId: string; vendorId: string; categoryId: string | null; shopName: string; title: string; priceMinor: number; payMinor: number; currency: string | null; discountPercent: number | null; photoPath: string | null; distanceM: number | null };
export const toOfferCard = (r: z.infer<typeof OfferCardRowSchema>): OfferCard => ({
  offerId: r.offer_id, vendorId: r.vendor_id, categoryId: r.category_id ?? null, shopName: r.shop_name ?? '', title: r.title, priceMinor: r.price_minor, payMinor: r.discount_price_minor, currency: r.currency ?? null,
  discountPercent: r.discount_percent ?? null, photoPath: r.photo_path ?? null, distanceM: r.distance_m ?? null,
});
export const OfferPercentRowSchema = z.object({ vendor_id: z.string().uuid(), percent: z.number().int().nullable() });
export const CategoryPercentRowSchema = z.object({ category_id: z.string().uuid(), percent: z.number().int().nullable() });

export const fulfilments = ['at_my_place', 'pickup', 'delivery'] as const;
export type Fulfilment = (typeof fulfilments)[number];
export const fulfilLabel: Readonly<Record<Fulfilment, string>> = labelMap({ at_my_place: 'shop.fulfil.at_my_place', pickup: 'shop.fulfil.pickup', delivery: 'shop.fulfil.delivery' });

// ----- Rows and views -----
export const SectionRowSchema = z.object({ id: z.string().uuid(), title: z.string(), sort: z.number().int() });
export type SectionView = { id: string; title: string; sort: number };
export const toSectionView = (r: z.infer<typeof SectionRowSchema>): SectionView => ({ id: r.id, title: r.title, sort: r.sort });

export const OfferFrontRowSchema = z.object({
  id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), currency: z.string().length(3).nullable().optional(), duration_minutes: z.number().int().nullable().optional(),
  discount_price_minor: z.number().int().nullable().optional(), discount_ends_on: z.string().nullable().optional(),
  section_id: z.string().uuid().nullable().optional(), stock: z.number().int().nullable().optional(), available: z.boolean().optional(),
  photo_path: z.string().nullable().optional(), offer_option_groups: OptionRowsSchema.optional(),
});
/** priceMinor is the Normal price; payMinor is what is charged today (the Discount price while it is live). */
export type OfferFront = { id: string; type: ItemType; title: string; priceMinor: number; payMinor: number; currency: string | null; discountPercent: number | null; durationMinutes: number | undefined; sectionId: string | null; stock: number | null; available: boolean; soldOut: boolean; photoPath: string | null; options: OptionGroup[] };
/** Sold out when the shop switched it off for today, or a counted item has none left. */
export const isSoldOut = (available: boolean, stock: number | null): boolean => !available || (stock !== null && stock <= 0);
export const toOfferFront = (r: z.infer<typeof OfferFrontRowSchema>): OfferFront => {
  const stock = r.stock ?? null;
  const available = r.available ?? true;
  const price = offerPrice(r.price_minor, r.discount_price_minor, r.discount_ends_on);
  return { id: r.id, type: toItemType(r.type), title: r.title, priceMinor: r.price_minor, payMinor: price.payMinor, currency: r.currency ?? null, discountPercent: price.percent, durationMinutes: r.duration_minutes ?? undefined, sectionId: r.section_id ?? null, stock, available, soldOut: isSoldOut(available, stock), photoPath: r.photo_path ?? null, options: toOptionGroups(r.offer_option_groups) };
};

/** Offers in the order of the shop's sections; items without a section come last. */
export const sortBySection = <T extends { sectionId: string | null; title: string }>(offers: readonly T[], sections: readonly SectionView[]): T[] => {
  const rank = (id: string | null): number => { const i = sections.findIndex((s) => s.id === id); return i === -1 ? sections.length : i; };
  return [...offers].sort((a, b) => rank(a.sectionId) - rank(b.sectionId) || a.title.localeCompare(b.title));
};

export const CouponRowSchema = z.object({
  id: z.string().uuid(), code: z.string(), percent_off: z.number().int().nullable(), amount_off_minor: z.number().int().nullable(), currency: z.string().length(3).nullable().optional(),
  min_total_minor: z.number().int(), max_uses: z.number().int().nullable(), used_count: z.number().int(), expires_at: z.string().nullable(), active: z.boolean(),
});
export type CouponView = { id: string; code: string; percentOff: number | null; amountOffMinor: number | null; currency: string | null; minTotalMinor: number; maxUses: number | null; usedCount: number; expiresAtMs: number | null; active: boolean };
export const toCouponView = (r: z.infer<typeof CouponRowSchema>): CouponView => ({
  id: r.id, code: r.code, percentOff: r.percent_off, amountOffMinor: r.amount_off_minor, currency: r.currency ?? null, minTotalMinor: r.min_total_minor,
  maxUses: r.max_uses, usedCount: r.used_count, expiresAtMs: r.expires_at === null ? null : Date.parse(r.expires_at), active: r.active,
});

export type CouponDraft = { code: string; kind: 'percent' | 'amount'; value: string; minTotalMajor: string; maxUses: string };
export const emptyCouponDraft: CouponDraft = { code: '', kind: 'percent', value: '', minTotalMajor: '', maxUses: '' };
/** Key of the problem with a coupon form, or null when it can be saved. */
export const couponProblem = (d: CouponDraft): 'shop.err.couponCode' | 'shop.err.couponValue' | 'shop.err.couponMin' | 'shop.err.couponUses' | null => {
  if (!/^[A-Za-z0-9]{3,16}$/.test(d.code.trim())) return 'shop.err.couponCode';
  const n = Number(d.value);
  if (!Number.isInteger(n) || n <= 0 || (d.kind === 'percent' && n > 90)) return 'shop.err.couponValue';
  if (d.minTotalMajor.trim() !== '' && !(Number.isInteger(Number(d.minTotalMajor)) && Number(d.minTotalMajor) >= 0)) return 'shop.err.couponMin';
  if (d.maxUses.trim() !== '' && !(Number.isInteger(Number(d.maxUses)) && Number(d.maxUses) > 0)) return 'shop.err.couponUses';
  return null;
};

/** The public shop page (what anyone on the web may see). */
export const PublicShopSchema = z.object({
  id: z.string().uuid(), shop_name: z.string(), description: z.string().nullable(), address: z.string().nullable(), comes_to_you: z.boolean(), online: z.boolean(),
  schedule: z.array(z.object({ weekday: z.number().int(), start: z.string(), end: z.string() })),
  profile_photo_path: z.string().nullable(),
  logo_path: z.string().nullable().optional(), banner_path: z.string().nullable().optional(), verified: z.boolean().optional(), founding: z.boolean().optional(), theme_color: z.string().nullable().optional(), currency: z.string().length(3).nullable().optional(),
  delivery: DeliveryRowSchema.omit({ currency: true }).nullable().optional(),
  rating: z.object({ average: z.number().nullable(), count: z.number().int() }).nullable(),
  sections: z.array(z.object({ id: z.string().uuid(), title: z.string() })),
  offers: z.array(z.object({ id: z.string().uuid(), type: z.string().optional(), title: z.string(), price_minor: z.number().int(), discount_price_minor: z.number().int().nullable().optional(), discount_percent: z.number().int().nullable().optional(), section_id: z.string().uuid().nullable(), sold_out: z.boolean(), options: z.array(z.object({ title: z.string(), pick: z.string(), choices: z.array(z.object({ title: z.string(), extra_minor: z.number().int() })) })).optional() })),
});
export type PublicShop = z.infer<typeof PublicShopSchema>;
