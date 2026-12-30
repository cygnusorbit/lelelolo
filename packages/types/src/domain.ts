import { z } from 'zod';

export const roles = ['master', 'franchise', 'vendor', 'customer', 'driver', 'affiliate', 'shop_staff'] as const;
export const RoleSchema = z.enum(roles);
export type Role = z.infer<typeof RoleSchema>;

export const offerTypes = ['service', 'product', 'expert_question', 'event', 'voucher'] as const;
export const OfferTypeSchema = z.enum(offerTypes);

/** What a vendor sells today: Services and Products (the other offer types come in later releases). */
export const itemTypes = ['service', 'product'] as const;
export const ItemTypeSchema = z.enum(itemTypes);
export type ItemType = z.infer<typeof ItemTypeSchema>;
/** Anything that is not a product counts as a service, including rows and phone drafts saved before the type existed. */
export const toItemType = (type: string | null | undefined): ItemType => (type === 'product' ? 'product' : 'service');

export const serviceLocations = ['at_customer', 'at_vendor', 'either', 'vendor_delivers', 'online'] as const;
export const ServiceLocationSchema = z.enum(serviceLocations);

export const paymentMethods = ['cash', 'bank_transfer', 'promptpay'] as const;
export const PaymentMethodSchema = z.enum(paymentMethods);

export const GeoPointSchema = z.object({
  lat: z.number().min(-90).max(90),
  lng: z.number().min(-180).max(180),
});
export type GeoPoint = z.infer<typeof GeoPointSchema>;

export const OfferSchema = z.object({
  id: z.string().uuid(),
  franchiseId: z.string().uuid(),
  vendorId: z.string().uuid(),
  categoryId: z.string().uuid(),
  type: OfferTypeSchema,
  title: z.string().min(1).max(120),
  priceMinor: z.number().int().nonnegative(),
  priceIsFrom: z.boolean().default(false),
  currency: z.string().length(3),
  durationMinutes: z.number().int().positive().optional(),
  serviceLocation: ServiceLocationSchema,
  paymentMethods: z.array(PaymentMethodSchema).min(1),
});
export type Offer = z.infer<typeof OfferSchema>;

export type PaymentMethodValue = (typeof paymentMethods)[number];

/** True for a database id (UUID). Route parameters and notification data are checked with this before use. */
export const isUuid = (v: unknown): v is string => typeof v === 'string' && z.string().uuid().safeParse(v).success;
export type ServiceLocationValue = (typeof serviceLocations)[number];
