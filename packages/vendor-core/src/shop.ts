import { z } from 'zod';
import { labelMap, translate } from '@lelelolo/i18n';
import { ItemTypeSchema, OptionGroupSchema, PaymentMethodSchema, ServiceLocationSchema, type ItemType, type ScheduleSlot, type ServiceLocationValue } from '@lelelolo/types';

export const OfferDraftSchema = z.object({
  id: z.string().uuid().optional(), // set once the offer exists on the server
  type: ItemTypeSchema.default('service'),
  title: z.string().trim().min(1, 'validation.addTitle').max(120),
  priceMinor: z.number().int().nonnegative(),
  /** The currency the prices were typed in. Another one than the shop's means: hidden until the price is typed again. */
  currency: z.string().length(3).nullable().optional(),
  /** Discount price (below the Normal price) and the last day it applies (yyyy-mm-dd); both optional. */
  discountPriceMinor: z.number().int().nonnegative().nullable().optional(),
  discountEndsOn: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).nullable().optional(),
  priceIsFrom: z.boolean().default(false),
  durationMinutes: z.number().int().positive().max(24 * 60).optional(),
  serviceLocation: ServiceLocationSchema,
  paymentMethods: z.array(PaymentMethodSchema).min(1, 'validation.payMethod'),
  active: z.boolean().default(true),
  /** How many are left; null when the vendor does not count. Orders lower it on the server. */
  stock: z.number().int().nonnegative().nullable().optional(),
  /** Options: groups of choices with their own extra price. Not loaded = undefined, and then a save leaves them alone. */
  options: z.array(OptionGroupSchema).optional(),
  /** Picture of the item (set with set_offer_photo, never sent with the item). */
  photoPath: z.string().nullable().optional(),
});
export type OfferDraft = z.infer<typeof OfferDraftSchema>;

/** Where a service can happen, and how a customer can get a product. The first one is the starting choice. */
export const locationsFor: Readonly<Record<ItemType, readonly ServiceLocationValue[]>> = {
  service: ['at_customer', 'at_vendor', 'either', 'online'],
  product: ['vendor_delivers', 'at_vendor', 'either'],
};

/** Move to Products: a product has no duration, and "I come to you" becomes "I deliver". */
export const moveToProducts = (o: OfferDraft): OfferDraft => ({
  ...o, type: 'product', durationMinutes: undefined,
  serviceLocation: locationsFor.product.includes(o.serviceLocation) ? o.serviceLocation : 'vendor_delivers',
});

/** The shop changed its currency after this price was typed, so the item stays hidden until the vendor types the new price. */
export const needsNewPrice = (o: OfferDraft, shopCurrency: string | null): boolean => shopCurrency !== null && o.currency != null && o.currency !== shopCurrency;

/** The same item: by server id, or the very same draft while it has none. */
export const isSameOffer = (a: OfferDraft, b: OfferDraft): boolean => a === b || (a.id !== undefined && a.id === b.id);

export type ShopDraft = {
  shopName: string;
  categoryId: string | null;
  profilePhotoUri: string | null;
  /** Where the photo lives on the server once uploaded (folder/file inside the vendor-photos bucket). */
  profilePhotoPath?: string | null;
  location?: { lat: number; lng: number } | null;
  offers: readonly OfferDraft[];
  schedule: readonly ScheduleSlot[];
};

export type PublishBlocker = 'shop_name' | 'category' | 'profile_photo' | 'location' | 'offer' | 'payment_method' | 'schedule';

/** What is still missing before a shop can be sent for approval. A profile photo is required (design: Vendors). */
export const publishBlockers = (shop: ShopDraft): PublishBlocker[] => {
  const blockers: PublishBlocker[] = [];
  if (shop.shopName.trim().length === 0) blockers.push('shop_name');
  if (!shop.categoryId) blockers.push('category');
  if (!shop.profilePhotoUri && !shop.profilePhotoPath) blockers.push('profile_photo');
  if (!shop.location) blockers.push('location');
  const activeOffers = shop.offers.filter((o) => o.active);
  if (activeOffers.length === 0) blockers.push('offer');
  else if (activeOffers.every((o) => o.paymentMethods.length === 0)) blockers.push('payment_method');
  if (shop.schedule.length === 0) blockers.push('schedule');
  return blockers;
};

export const blockerText: Readonly<Record<PublishBlocker, string>> = labelMap({
  shop_name: 'blocker.shop_name', category: 'blocker.category', profile_photo: 'blocker.profile_photo', location: 'blocker.location',
  offer: 'blocker.offer', payment_method: 'blocker.payment_method', schedule: 'blocker.schedule',
});

/** Vendors go offline automatically after inactivity set by admin (design: Vendors). */
export const shouldGoOffline = (lastActiveAtMs: number, nowMs: number, limitMinutes: number): boolean => limitMinutes > 0 && nowMs - lastActiveAtMs >= limitMinutes * 60_000;

export type ApprovalState = 'draft' | 'pending' | 'approved' | 'rejected';
/** Going online needs approval, readiness and a published shop; unapproved vendors never appear on the map. */
export const canGoOnline = (approval: ApprovalState, blockers: readonly PublishBlocker[]): { ok: true } | { ok: false; reason: string } => {
  if (blockers.length > 0) return { ok: false, reason: blockerText[blockers[0] as PublishBlocker] };
  if (approval === 'draft') return { ok: false, reason: translate('shop.sendFirst') };
  if (approval === 'pending') return { ok: false, reason: translate('shop.waiting') };
  if (approval === 'rejected') return { ok: false, reason: translate('shop.rejected') };
  return { ok: true };
};
