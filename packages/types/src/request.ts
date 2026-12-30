import { z } from 'zod';
import { translate } from '@lelelolo/i18n';
import { PaymentMethodSchema } from './domain';

/** Request now: how long a request stays open. How far the search reaches, and when it widens, is set by the Master (see dispatch.ts, migration 0023). */
export const REQUEST_EXPIRY_MINUTES = 10;
export const REQUEST_MAX_NOTE = 500;
export const REQUEST_MAX_OPEN = 3;

export const requestSecondsLeft = (expiresAtMs: number, nowMs: number): number => Math.max(0, Math.ceil((expiresAtMs - nowMs) / 1000));
export const formatCountdown = (seconds: number): string => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export const requestStatuses = ['open', 'matched', 'cancelled'] as const;
export const RequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(), currency: z.string().length(3).nullable().optional(),
  payment_method: PaymentMethodSchema, status: z.enum(requestStatuses), order_id: z.string().uuid().nullable(),
  created_at: z.string(), expires_at: z.string(),
});
export type RequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; currency: string | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  status: (typeof requestStatuses)[number]; orderId: string | null; createdAtMs: number; expiresAtMs: number;
};
export const toRequestView = (r: z.infer<typeof RequestRowSchema>): RequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, currency: r.currency ?? null, paymentMethod: r.payment_method, status: r.status,
  orderId: r.order_id, createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at),
});
/** Open and not yet expired (the database only flips the status when someone chooses or cancels). */
export const isRequestOpen = (r: Pick<RequestView, 'status' | 'expiresAtMs'>, nowMs: number): boolean => r.status === 'open' && nowMs < r.expiresAtMs;
/** Short status for a requests list. An open request past its time shows as Expired. */
export const requestStatusText = (r: Pick<RequestView, 'status' | 'expiresAtMs'>, nowMs: number): string =>
  translate(r.status === 'matched' ? 'request.status.matched' : r.status === 'cancelled' ? 'order.status.cancelled' : isRequestOpen(r, nowMs) ? 'request.status.open' : 'request.status.expired');

/** An offer from a vendor, as the customer sees it. */
export const OfferRowSchema = z.object({
  id: z.string().uuid(), vendor_id: z.string().uuid(), shop_name: z.string(), price_minor: z.number().int(), currency: z.string().length(3).nullable().optional(), eta_minutes: z.number().int(),
  distance_m: z.number().nullable(), created_at: z.string(),
});
export type RequestOfferView = { id: string; vendorId: string; shopName: string; priceMinor: number; currency: string | null; etaMinutes: number; distanceM: number | null };
export const toOfferView = (r: z.infer<typeof OfferRowSchema>): RequestOfferView => ({
  id: r.id, vendorId: r.vendor_id, shopName: r.shop_name.trim() === '' ? 'Vendor' : r.shop_name, priceMinor: r.price_minor, currency: r.currency ?? null, etaMinutes: r.eta_minutes, distanceM: r.distance_m,
});

/** A request as a vendor sees it: rounded area only. */
export const OpenRequestRowSchema = z.object({
  id: z.string().uuid(), category_id: z.string().uuid(), note: z.string(), budget_minor: z.number().int().nullable(), currency: z.string().length(3).nullable().optional(),
  payment_method: PaymentMethodSchema, distance_m: z.number(), created_at: z.string(), expires_at: z.string(),
  my_offer_status: z.enum(['offered', 'chosen', 'declined', 'withdrawn']).nullable(), my_offer_id: z.string().uuid().nullable(),
});
export type OpenRequestView = {
  id: string; categoryId: string; note: string; budgetMinor: number | null; currency: string | null; paymentMethod: z.infer<typeof PaymentMethodSchema>;
  distanceM: number; createdAtMs: number; expiresAtMs: number; myOfferStatus: 'offered' | 'chosen' | 'declined' | 'withdrawn' | null; myOfferId: string | null;
};
export const toOpenRequestView = (r: z.infer<typeof OpenRequestRowSchema>): OpenRequestView => ({
  id: r.id, categoryId: r.category_id, note: r.note, budgetMinor: r.budget_minor, currency: r.currency ?? null, paymentMethod: r.payment_method, distanceM: r.distance_m,
  createdAtMs: Date.parse(r.created_at), expiresAtMs: Date.parse(r.expires_at), myOfferStatus: r.my_offer_status, myOfferId: r.my_offer_id,
});

export const NewRequestSchema = z.object({
  categoryId: z.string().uuid('validation.chooseService'),
  note: z.string().trim().max(REQUEST_MAX_NOTE, `validation.noteMax|${REQUEST_MAX_NOTE}`),
  budgetMinor: z.number().int().nonnegative().max(100_000_000).nullable(),
  paymentMethod: PaymentMethodSchema,
  location: z.object({ lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180) }, { required_error: 'validation.shareLocation' }),
});
export type NewRequest = z.infer<typeof NewRequestSchema>;
export const createRequestRpcArgs = (r: NewRequest) => ({
  p_category: r.categoryId, p_note: r.note, p_budget_minor: r.budgetMinor, p_payment: r.paymentMethod, p_lat: r.location.lat, p_lng: r.location.lng,
});

export const AnswerSchema = z.object({
  priceMinor: z.number().int('validation.price').min(0, 'validation.price').max(100_000_000),
  etaMinutes: z.number().int('validation.minutesWhole').min(1, 'validation.etaMin').max(600, 'validation.etaMax'),
});
