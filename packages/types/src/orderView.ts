import { z } from 'zod';
import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';
import { PaymentMethodSchema } from './domain';
import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';

// ----- Rows as the database returns them (snake_case), validated before the apps use them -----
export const OrderRowSchema = z.object({
  id: z.string().uuid(),
  vendor_id: z.string().uuid(),
  customer_id: z.string().uuid(),
  status: OrderStatusSchema,
  locked_price_minor: z.number().int(),
  approved_extras_minor: z.number().int(),
  payment_method: PaymentMethodSchema,
  booked_start: z.string().nullable(),
  booked_end: z.string().nullable(),
  proof_photo_count: z.number().int(),
  created_at: z.string(),
  franchises: z.object({ timezone: z.string() }).nullable().optional(), // from select('*, franchises(timezone)')
});
export const OrderItemRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), quantity: z.number().int(),
});
export const extraStatuses = ['proposed', 'approved', 'declined'] as const;
export const ExtraRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), description: z.string(), amount_minor: z.number().int(),
  status: z.enum(extraStatuses), created_at: z.string(),
});
export const MessageRowSchema = z.object({
  id: z.string().uuid(), conversation_id: z.string().uuid(), sender_id: z.string().uuid(), body: z.string(), created_at: z.string(), image_path: z.string().nullable().optional(),
});

/** Proof, before and after photos of an order. `path` lives in the private order-photos bucket. */
export const photoKinds = ['before', 'after', 'proof'] as const;
export const photoLabel: Readonly<Record<(typeof photoKinds)[number], string>> = { before: 'Before', after: 'After', proof: 'Proof of work' };
export const OrderPhotoRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), kind: z.enum(photoKinds), path: z.string(), taken_at: z.string(),
  lat: z.number().nullable(), lng: z.number().nullable(),
});
export type OrderPhotoView = { id: string; kind: (typeof photoKinds)[number]; path: string; takenAtMs: number; lat: number | null; lng: number | null };
export const toOrderPhotoView = (row: z.infer<typeof OrderPhotoRowSchema>): OrderPhotoView => ({ id: row.id, kind: row.kind, path: row.path, takenAtMs: Date.parse(row.taken_at), lat: row.lat, lng: row.lng });

export type OrderView = {
  id: string; vendorId: string; customerId: string; status: OrderStatus;
  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
  bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number; timeZone: string;
};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
export type MessageView = { id: string; conversationId: string; senderId: string; body: string; imagePath: string | null; createdAtMs: number };

const ms = (iso: string): number => Date.parse(iso);
const msOrNull = (iso: string | null): number | null => (iso === null ? null : ms(iso));

/** Price lock: the total is the locked price plus customer-approved extras. Nothing else can change it. */
export const toOrderView = (row: z.infer<typeof OrderRowSchema>): OrderView => ({
  id: row.id, vendorId: row.vendor_id, customerId: row.customer_id, status: row.status,
  lockedPriceMinor: row.locked_price_minor, approvedExtrasMinor: row.approved_extras_minor,
  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
  bookedStartMs: msOrNull(row.booked_start), bookedEndMs: msOrNull(row.booked_end),
  proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at), timeZone: row.franchises?.timezone ?? DEFAULT_TIME_ZONE,
});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
export const toMessageView = (row: z.infer<typeof MessageRowSchema>): MessageView => ({ id: row.id, conversationId: row.conversation_id, senderId: row.sender_id, body: row.body, imagePath: row.image_path ?? null, createdAtMs: ms(row.created_at) });

// ----- Wording -----
export const statusLabel: Readonly<Record<OrderStatus, string>> = {
  requested: 'Waiting for the provider', accepted: 'Accepted', on_the_way: 'On the way', arrived: 'Arrived',
  started: 'In progress', done: 'Done', cancelled: 'Cancelled',
};
export const paymentLabel = { cash: 'Cash', bank_transfer: 'Bank transfer', promptpay: 'PromptPay' } as const;

/** Whole baht without decimals, otherwise two decimals. Written by hand so it behaves the same on every phone. */
export const formatBaht = (minor: number): string => {
  const negative = minor < 0;
  const abs = Math.abs(minor);
  const whole = Math.floor(abs / 100).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  const cents = abs % 100;
  return `${negative ? '-' : ''}฿${whole}${cents === 0 ? '' : `.${String(cents).padStart(2, '0')}`}`;
};

// ----- What each side may do next (the database enforces the same rules) -----
export type OrderAction = { to: OrderStatus; label: string; blockedReason?: string };

export const customerCanCancel = (status: OrderStatus): boolean => canTransition(status, 'cancelled');

export const vendorActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] => {
  const next: Readonly<Record<OrderStatus, readonly OrderAction[]>> = {
    requested: [{ to: 'accepted', label: 'Accept' }, { to: 'cancelled', label: 'Decline' }],
    accepted: [{ to: 'on_the_way', label: 'On my way' }, { to: 'started', label: 'Start work' }, { to: 'cancelled', label: 'Cancel order' }],
    on_the_way: [{ to: 'arrived', label: 'I have arrived' }, { to: 'cancelled', label: 'Cancel order' }],
    arrived: [{ to: 'started', label: 'Start work' }, { to: 'cancelled', label: 'Cancel order' }],
    started: [
      proofPhotoCount >= 1 ? { to: 'done', label: 'Mark as done' } : { to: 'done', label: 'Mark as done', blockedReason: 'Add a proof photo first' },
      { to: 'cancelled', label: 'Cancel order' },
    ],
    done: [], cancelled: [],
  };
  return [...next[status]];
};

/** Turns database error text into words a customer or provider can act on. */
export const friendlyOrderError = (message: string): string => {
  const rules: readonly (readonly [RegExp, string])[] = [
    [/already booked/i, 'That time was just taken. Please pick another time'],
    [/not working at that time/i, 'The provider is not working at that time. Pick a time inside their hours'],
    [/choose a time in the future/i, 'Pick a time that has not passed yet'],
    [/finish on the same day/i, 'That booking would run past midnight. Pick an earlier time'],
    [/not in your area/i, 'This provider is not in your area yet'],
    [/not available/i, 'This provider is not available right now'],
    [/sign in first|jwt|not authenticated/i, 'Please sign in first'],
    [/only customers/i, 'Only customer accounts can do this'],
    [/proof photo required/i, 'Add a proof photo before marking the job done'],
    [/illegal order transition/i, 'This order has already moved on. Refresh and try again'],
    [/already decided/i, 'This extra charge was already answered'],
    [/service not found/i, 'That service is no longer offered'],
    [/no longer open/i, 'This request is no longer open'],
    [/no longer available/i, 'That offer is no longer available'],
    [/too many open requests/i, 'You already have 3 open requests. Cancel one to start another'],
    [/cannot be requested instantly/i, 'This service cannot be requested instantly. Open the provider and order instead'],
    [/offer not found|request not found/i, 'That request or offer could not be found'],
    [/invalid arrival time/i, 'Enter the arrival time in minutes, from 1 to 600'],
    [/only customers can make a request/i, 'Only customer accounts can make a request'],
    [/only providers can answer/i, 'Only provider accounts can answer requests'],
    [/photos can be added once/i, 'You can add photos once you have arrived, until the job is done'],
    [/only the provider can add photos/i, 'Only the provider of this order can add photos'],
    [/too many photos/i, 'This order already has the maximum number of photos'],
    [/invalid photo path/i, 'That photo could not be saved. Please pick it again'],
    [/invalid quantity/i, 'Choose a quantity between 1 and 99'],
    [/must be approved before going online/i, 'Your shop must be approved before you can go online'],
    [/only the franchise can approve/i, 'Only your franchise can approve a shop'],
    [/choose a category first/i, 'Choose a category first'],
    [/every service needs a title/i, 'Every service needs a title'],
    [/choose at least one payment method/i, 'Choose at least one payment method for every service'],
    [/invalid weekly hours/i, 'Check your weekly hours: each opening time must be before its closing time'],
    [/invalid price/i, 'Check the price of your services'],
    [/not linked to a franchise/i, 'Your account is not linked to a city yet. Please contact support'],
    [/only the master account/i, 'Only the master account can do this'],
    [/this role cannot be set here|this account type cannot be changed/i, 'This account type cannot be changed here'],
    [/franchise not found/i, 'Choose a franchise first'],
    [/user not found/i, 'No account was found with that phone number'],
    [/rate must be between/i, 'The commission rate must be between 0% and 20%'],
    [/code not found/i, 'That code was not found. Check it and try again'],
    [/you cannot use your own code/i, 'You cannot use your own code'],
    [/already used a code/i, 'You already used a code'],
    [/only providers can use an affiliate code/i, 'Only provider accounts can use an affiliate code'],
    [/before your shop is approved/i, 'Codes can only be used before your shop is approved'],
    [/commission not found or already paid/i, 'That commission was not found or is already paid'],
    [/invalid payment amount|payment reference is required/i, 'Enter the payment amount and its reference'],
    [/affiliate not found/i, 'That affiliate was not found'],
    [/^not allowed$/i, 'You do not have access to this page'],
  ];
  const missing = /shop is not ready: add your (.+)/i.exec(message);
  if (missing?.[1]) return `Add your ${missing[1]} before sending for approval`;
  const hit = rules.find(([re]) => re.test(message));
  return hit ? hit[1] : 'Something went wrong. Please try again';
};

/** "Fri 11 Dec, 10:00" in the provider's time zone, or null for an order with no booked time. */
export const formatOrderTime = (order: Pick<OrderView, 'bookedStartMs' | 'timeZone'>): string | null =>
  order.bookedStartMs === null ? null : formatLocalDateTime(order.bookedStartMs, utcOffsetMinutes(order.timeZone, order.bookedStartMs));

/** The provider can add an extra charge while the job is active (matches enforce_extra_rules in 0003). */
export const canProposeExtra = (status: OrderStatus): boolean => status === 'accepted' || status === 'on_the_way' || status === 'arrived' || status === 'started';

/** Open jobs first (soonest booking first), then finished ones (newest first). */
export const sortOrdersForInbox = (orders: readonly OrderView[]): OrderView[] => {
  const open = (o: OrderView): boolean => o.status !== 'done' && o.status !== 'cancelled';
  return [...orders].sort((a, b) => {
    if (open(a) !== open(b)) return open(a) ? -1 : 1;
    if (open(a)) return (a.bookedStartMs ?? a.createdAtMs) - (b.bookedStartMs ?? b.createdAtMs);
    return b.createdAtMs - a.createdAtMs;
  });
};
