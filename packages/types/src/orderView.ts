import { z } from 'zod';
import { labelMap, translate, type TranslationKey } from '@lelelolo/i18n';
import { formatLocalDateTime, utcOffsetMinutes } from './booking';
import { activeTimeZone } from './countrySettings';
import { PaymentMethodSchema } from './domain';
import { OrderStatusSchema, canTransition, type OrderStatus } from './orders';
import { fulfilments, type Fulfilment } from './shopfront';

// ----- Rows as the database returns them (snake_case), validated before the apps use them -----
export const OrderRowSchema = z.object({
  id: z.string().uuid(),
  vendor_id: z.string().uuid(),
  customer_id: z.string().uuid(),
  status: OrderStatusSchema,
  locked_price_minor: z.number().int(),
  // The currency the order was placed in; it never changes.
  currency: z.string().length(3).nullable().optional(),
  approved_extras_minor: z.number().int(),
  // Migration 0112: already inside locked_price_minor.
  delivery_fee_minor: z.number().int().optional(),
  payment_method: PaymentMethodSchema,
  booked_start: z.string().nullable(),
  booked_end: z.string().nullable(),
  proof_photo_count: z.number().int(),
  created_at: z.string(),
  // Phase 10 (migration 0014). Optional so rows from an older database still read.
  cancel_reason: z.string().nullable().optional(),
  reschedule_count: z.number().int().optional(),
  completion_confirmed_at: z.string().nullable().optional(),
  completion_method: z.string().nullable().optional(),
  vendor_paid_at: z.string().nullable().optional(),
  customer_paid_confirmed_at: z.string().nullable().optional(),
  // Phase 36 (migration 0048). Optional so rows from an older database still read.
  assigned_driver: z.string().uuid().nullable().optional(),
  // Kitchen / BackStore (migration 0113) and how the order reaches the customer. Optional so rows from an older database still read.
  ready_at: z.string().nullable().optional(),
  fulfilment: z.enum(fulfilments).optional(),
  franchises: z.object({ timezone: z.string() }).nullable().optional(), // from select('*, franchises(timezone)')
});
export const OrderItemRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), title: z.string(), price_minor: z.number().int(), quantity: z.number().int(),
  choices: z.array(z.object({ title: z.string(), extra_minor: z.number().int() })).optional(), // what was picked that day (migration 0112)
});
export const extraStatuses = ['proposed', 'approved', 'declined'] as const;
export const ExtraRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), description: z.string(), amount_minor: z.number().int(),
  status: z.enum(extraStatuses), created_at: z.string(),
});
export const MessageRowSchema = z.object({
  id: z.string().uuid(), conversation_id: z.string().uuid(), sender_id: z.string().uuid(), body: z.string(), created_at: z.string(), image_path: z.string().nullable().optional(), image_paths: z.array(z.string()).nullable().optional(),
});

/** Proof, before and after photos of an order. `path` lives in the private order-photos bucket. */
export const photoKinds = ['before', 'after', 'proof'] as const;
export const photoLabel: Readonly<Record<(typeof photoKinds)[number], string>> = labelMap({ before: 'photo.before', after: 'photo.after', proof: 'photo.proof' });
export const OrderPhotoRowSchema = z.object({
  id: z.string().uuid(), order_id: z.string().uuid(), kind: z.enum(photoKinds), path: z.string(), taken_at: z.string(),
  lat: z.number().nullable(), lng: z.number().nullable(),
});
export type OrderPhotoView = { id: string; kind: (typeof photoKinds)[number]; path: string; takenAtMs: number; lat: number | null; lng: number | null };
export const toOrderPhotoView = (row: z.infer<typeof OrderPhotoRowSchema>): OrderPhotoView => ({ id: row.id, kind: row.kind, path: row.path, takenAtMs: Date.parse(row.taken_at), lat: row.lat, lng: row.lng });

export type OrderView = {
  id: string; vendorId: string; customerId: string; status: OrderStatus;
  lockedPriceMinor: number; approvedExtrasMinor: number; totalMinor: number;
  /** The part of the locked price that is the delivery fee. */
  deliveryFeeMinor: number;
  /** The currency of every amount of this order. Null only for a row from an older database (then the Country's). */
  currency: string | null;
  paymentMethod: z.infer<typeof PaymentMethodSchema>;
  bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number; timeZone: string;
  cancelReason: string | null; rescheduleCount: number; completionConfirmed: boolean; completionMethod: 'code' | 'customer' | null;
  vendorMarkedPaid: boolean; paymentConfirmed: boolean;
  /** The Team driver the vendor assigned, or null when the vendor does the job. */
  assignedDriverId: string | null;
  /** Accepted and marked Ready in Kitchen / BackStore. */
  ready: boolean;
  fulfilment: Fulfilment | null;
};
export type OrderItemView = { id: string; orderId: string; title: string; priceMinor: number; quantity: number; choices: string };
export type ExtraView = { id: string; orderId: string; description: string; amountMinor: number; status: (typeof extraStatuses)[number]; createdAtMs: number };
/** The most photos one chat message can carry (the same limit is in the database, migration 0030). */
export const MAX_CHAT_PHOTOS = 4;
export type MessageView = { id: string; conversationId: string; senderId: string; body: string; imagePath: string | null; imagePaths: string[]; createdAtMs: number };

const ms = (iso: string): number => Date.parse(iso);
const msOrNull = (iso: string | null): number | null => (iso === null ? null : ms(iso));

/** Price lock: the total is the locked price plus customer-approved extras. Nothing else can change it. */
export const toOrderView = (row: z.infer<typeof OrderRowSchema>): OrderView => ({
  id: row.id, vendorId: row.vendor_id, customerId: row.customer_id, status: row.status,
  lockedPriceMinor: row.locked_price_minor, approvedExtrasMinor: row.approved_extras_minor, currency: row.currency ?? null, deliveryFeeMinor: row.delivery_fee_minor ?? 0,
  totalMinor: row.locked_price_minor + row.approved_extras_minor, paymentMethod: row.payment_method,
  bookedStartMs: msOrNull(row.booked_start), bookedEndMs: msOrNull(row.booked_end),
  proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at), timeZone: row.franchises?.timezone ?? activeTimeZone(),
  cancelReason: row.cancel_reason ?? null, rescheduleCount: row.reschedule_count ?? 0,
  completionConfirmed: (row.completion_confirmed_at ?? null) !== null,
  completionMethod: row.completion_method === 'code' || row.completion_method === 'customer' ? row.completion_method : null,
  vendorMarkedPaid: (row.vendor_paid_at ?? null) !== null, paymentConfirmed: (row.customer_paid_confirmed_at ?? null) !== null,
  assignedDriverId: row.assigned_driver ?? null,
  ready: row.status === 'accepted' && (row.ready_at ?? null) !== null, fulfilment: row.fulfilment ?? null,
});
export const toItemView = (row: z.infer<typeof OrderItemRowSchema>): OrderItemView => ({ id: row.id, orderId: row.order_id, title: row.title, priceMinor: row.price_minor, quantity: row.quantity, choices: (row.choices ?? []).map((c) => c.title).join(', ') });
export const toExtraView = (row: z.infer<typeof ExtraRowSchema>): ExtraView => ({ id: row.id, orderId: row.order_id, description: row.description, amountMinor: row.amount_minor, status: row.status, createdAtMs: ms(row.created_at) });
export const toMessageView = (row: z.infer<typeof MessageRowSchema>): MessageView => ({ id: row.id, conversationId: row.conversation_id, senderId: row.sender_id, body: row.body, imagePath: row.image_path ?? null, imagePaths: row.image_paths && row.image_paths.length > 0 ? row.image_paths : row.image_path ? [row.image_path] : [], createdAtMs: ms(row.created_at) });

// ----- Wording -----
export const statusLabel: Readonly<Record<OrderStatus, string>> = labelMap({
  requested: 'order.status.requested', accepted: 'order.status.accepted', on_the_way: 'order.status.on_the_way', arrived: 'order.status.arrived',
  started: 'order.status.started', done: 'order.status.done', cancelled: 'order.status.cancelled',
});
/** The status people read: an accepted order that Kitchen / BackStore marked Ready says Ready. */
export const orderStatusText = (order: Pick<OrderView, 'status' | 'ready'>): string => (order.ready ? translate('order.status.ready') : statusLabel[order.status]);
export const paymentLabel = labelMap({ cash: 'pay.cash', bank_transfer: 'pay.bank_transfer', promptpay: 'pay.promptpay' });

/** The six things the database can say are missing before a shop can be approved, as message keys. */
const missingItems: Readonly<Record<string, TranslationKey>> = {
  'shop name': 'shopMissing.shopName', category: 'shopMissing.category', 'profile photo': 'shopMissing.profilePhoto',
  'shop location': 'shopMissing.shopLocation', 'weekly hours': 'shopMissing.weeklyHours', 'a service or product': 'shopMissing.service',
};
const missingItem = (name: string): string => { const key = missingItems[name.trim().toLowerCase()]; return key ? translate(key) : name; };

// ----- What each side may do next (the database enforces the same rules) -----
export type OrderAction = { to: OrderStatus; label: string; blockedReason?: string };

export const customerCanCancel = (status: OrderStatus): boolean => canTransition(status, 'cancelled');

/** The longest Address details the database keeps (migration 0119). */
export const ADDRESS_DETAILS_MAX = 300;
/** The customer may write or change the Address details of a delivery until the order is On my way. */
export const canChangeAddress = (order: Pick<OrderView, 'status' | 'fulfilment'>): boolean => order.fulfilment === 'delivery' && (order.status === 'requested' || order.status === 'accepted');
/** The vendor and the assigned driver see the Address details once the order is accepted (the database hides them before). */
export const showsAddress = (order: Pick<OrderView, 'status' | 'fulfilment'>): boolean => order.fulfilment === 'delivery' && order.status !== 'requested' && order.status !== 'cancelled';

export const vendorActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] => {
  const cancel: OrderAction = { to: 'cancelled', label: translate('action.cancelOrder') };
  const next: Readonly<Record<OrderStatus, readonly OrderAction[]>> = {
    requested: [{ to: 'accepted', label: translate('action.accept') }, { to: 'cancelled', label: translate('action.decline') }],
    accepted: [{ to: 'on_the_way', label: translate('action.onMyWay') }, { to: 'started', label: translate('action.startWork') }, cancel],
    on_the_way: [{ to: 'arrived', label: translate('action.arrived') }, cancel],
    arrived: [{ to: 'started', label: translate('action.startWork') }, cancel],
    started: [
      proofPhotoCount >= 1 ? { to: 'done', label: translate('action.markDone') } : { to: 'done', label: translate('action.markDone'), blockedReason: translate('action.proofFirst') },
      cancel,
    ],
    done: [], cancelled: [],
  };
  return [...next[status]];
};

/** A driver moves a job forward only: no Accept, Decline or Cancel (the vendor does those; the database enforces it, migration 0048). */
export const driverActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] =>
  vendorActions(status, proofPhotoCount).filter((a) => a.to !== 'cancelled' && a.to !== 'accepted');

/** Turns database error text into words a customer or vendor can act on. */
export const friendlyOrderError = (message: string): string => {
  const rules: readonly (readonly [RegExp, TranslationKey])[] = [
    [/sold out/i, 'err.voucherSoldOut'],
    [/not enough coins/i, 'err.notEnoughCoins'],
    [/most of this voucher/i, 'err.voucherLimit'],
    [/your own voucher/i, 'err.ownVoucher'],
    [/voucher was already used/i, 'err.voucherUsed'],
    [/voucher has expired/i, 'err.voucherExpired'],
    [/only a vendor can do this/i, 'err.vendorsOnly'],
    [/voucher not found/i, 'err.notFound'],
    [/already booked/i, 'err.slotTaken'],
    [/not working at that time/i, 'err.notWorking'],
    [/choose a time in the future/i, 'err.pastTime'],
    [/finish on the same day/i, 'err.pastMidnight'],
    [/not in your area/i, 'err.notInArea'],
    [/delivery is not available/i, 'err.dlvUnavailable'],
    [/not available/i, 'err.notAvailable'],
    [/sign in first|jwt|not authenticated/i, 'err.signInFirst'],
    [/only customers/i, 'err.customersOnly'],
    [/proof photo required/i, 'err.proofRequired'],
    [/illegal order transition/i, 'err.orderMovedOn'],
    [/already decided/i, 'err.extraAnswered'],
    [/service not found/i, 'err.serviceGone'],
    [/no longer open/i, 'err.requestClosed'],
    [/no longer available/i, 'err.offerGone'],
    [/too many open requests/i, 'err.tooManyRequests'],
    [/cannot be requested instantly/i, 'err.notInstant'],
    [/offer not found|request not found|order not found/i, 'err.notFound'],
    [/invalid arrival time/i, 'err.badArrival'],
    [/only customers can make a request/i, 'err.customersRequest'],
    [/only providers can answer/i, 'err.providersAnswer'],
    [/photos can be added once/i, 'err.photosWindow'],
    [/only the provider can add photos/i, 'err.photosProviderOnly'],
    [/too many photos/i, 'err.photosMax'],
    [/invalid photo path/i, 'err.photoBad'],
    [/colours too close together|hex value like/i, 'err.coloursUnreadable'],
    [/set up coins first/i, 'err.coinsSetUp'],
    [/a rate cannot start in the past/i, 'err.rateInPast'],
    [/only a rate that has not started/i, 'err.rateStarted'],
    [/the month must look like/i, 'err.monthFormat'],
    [/payout not found or already paid/i, 'err.payoutPaid'],
    [/already has a referral/i, 'err.franchiseReferred'],
    [/flag not found/i, 'err.flagGone'],
    [/only white-label franchises/i, 'err.whiteLabelOnly'],
    [/invalid quantity/i, 'err.quantity'],
    [/must be approved before going online/i, 'err.approveFirst'],
    [/only the franchise can approve/i, 'err.franchiseApproves'],
    [/choose a category first/i, 'err.chooseCategory'],
    [/every service needs a title/i, 'err.serviceTitle'],
    [/choose at least one payment method/i, 'err.paymentMethod'],
    [/invalid weekly hours/i, 'err.weeklyHours'],
    [/share your location for the delivery/i, 'err.dlvLocation'],
    [/outside the delivery distance/i, 'err.dlvTooFar'],
    [/minimum order for delivery/i, 'err.dlvMin'],
    [/the delivery fee changed/i, 'err.dlvChanged'],
    [/address details are for delivery/i, 'err.addrDeliveryOnly'],
    [/address details can no longer change/i, 'err.addrLocked'],
    [/address details are too long/i, 'err.addrTooLong'],
    [/set the shop location first/i, 'err.shopLocationFirst'],
    [/pick one of each option|these options cannot be ordered/i, 'err.optionsChanged'],
    [/invalid delivery amount/i, 'field.err.money'],
    [/every option group needs|needs 1 to 30 choices|every choice needs|needs a choice that is available|at most 10 option/i, 'opt.err.choices'],
    [/invalid price/i, 'err.price'],
    [/price in the shop currency/i, 'err.priceCurrency'],
    [/this currency is not offered/i, 'err.currencyNotOffered'],
    [/your franchise sets this/i, 'err.setByFranchise'],
    [/price waiting on a request/i, 'err.answerWaiting'],
    [/coupon is in another currency/i, 'err.couponCurrency'],
    [/not linked to a franchise/i, 'err.noFranchise'],
    [/only the master account/i, 'err.masterOnly'],
    [/this role cannot be set here|this account type cannot be changed/i, 'err.roleFixed'],
    [/franchise not found/i, 'err.chooseFranchise'],
    [/user not found/i, 'err.noUserPhone'],
    [/rate must be between/i, 'err.rate'],
    [/code not found/i, 'err.codeNotFound'],
    [/you cannot use your own code/i, 'err.ownCode'],
    [/already used a code/i, 'err.codeUsed'],
    [/only providers can use an affiliate code/i, 'err.providersCode'],
    [/before your shop is approved/i, 'err.codeBeforeApproval'],
    [/commission not found or already paid/i, 'err.commissionPaid'],
    [/invalid payment amount|payment reference is required/i, 'err.paymentRef'],
    [/affiliate not found/i, 'err.affiliateNotFound'],
    [/you can review an order after it is done/i, 'err.reviewNotDone'],
    [/already has a review/i, 'err.reviewExists'],
    [/rating must be 1 to 5/i, 'err.reviewRating'],
    [/the review is too long/i, 'err.reviewTooLong'],
    [/use at most 5 tags|tags must not repeat|unknown tag/i, 'err.reviewTags'],
    [/at most 4 photos|photos must be in your own folder/i, 'err.reviewPhotos'],
    [/the reply is empty|the reply is too long/i, 'err.replyBad'],
    [/review not found/i, 'err.reviewGone'],
    [/cannot vote on your own review/i, 'err.ownVote'],
    [/you cannot report your own review/i, 'err.ownReport'],
    [/unknown reason|the note is too long/i, 'err.reportBad'],
    [/you can rate a customer after the order is done/i, 'err.rateCustomerNotDone'],
    [/you already rated this customer/i, 'err.alreadyRated'],
    [/you cannot message this person/i, 'err.cannotMessage'],
    [/the message is empty/i, 'err.msgEmpty'],
    [/the message is too long/i, 'err.msgLong'],
    [/too many messages/i, 'err.tooManyMessages'],
    [/you cannot block yourself|you cannot report yourself/i, 'err.selfAction'],
    [/target not found/i, 'err.targetGone'],
    [/too late to reschedule/i, 'err.tooLateReschedule'],
    [/only twice/i, 'err.rescheduleLimit'],
    [/only bookings with a time/i, 'err.noBooking'],
    [/no longer be changed/i, 'err.orderClosedChange'],
    [/cannot be reported as a no-show/i, 'err.noShowNotAllowed'],
    [/wait a little longer/i, 'err.noShowTooEarly'],
    [/wrong code/i, 'err.wrongCode'],
    [/not started yet/i, 'err.notStarted'],
    [/not marked this paid/i, 'err.notMarkedPaid'],
    [/not enough stock/i, 'err.noStock'],
    [/only products has no time slot/i, 'err.productsNoTime'],
    [/unknown offer/i, 'err.targetGone'],
    [/too many offers/i, 'err.tooMany'],
    [/not available today/i, 'err.notToday'],
    [/coupon cannot be used/i, 'err.badCoupon'],
    [/pickup is not available/i, 'err.noPickup'],
    [/already have a coupon/i, 'err.couponExists'],
    [/too many (sections|coupons)/i, 'err.tooMany'],
    [/section not found|offer not found|coupon not found/i, 'err.targetGone'],
    [/already has an open dispute/i, 'err.disputeOpen'],
    [/only finished orders can be disputed/i, 'err.disputeNotDone'],
    [/too old to dispute/i, 'err.disputeOld'],
    [/say what went wrong|the reason is too long/i, 'err.disputeReason'],
    [/code not found/i, 'err.codeNotFound'],
    [/you cannot use your own code|you cannot claim your own invite/i, 'err.ownCode'],
    [/already used a code|already claimed an invite|invite was already used/i, 'err.codeUsed'],
    [/codes can only be used before/i, 'err.codeTooLate'],
    [/too many invites/i, 'err.tooManyInvites'],
    [/email address looks wrong/i, 'err.email'],
    [/^territory: /i, 'err.territoryShape'],
    [/web address is already used/i, 'err.subdomainUsed'],
    [/web address is not allowed/i, 'err.subdomainBad'],
    [/LINE account looks wrong/i, 'err.lineBad'],
    [/display name is too long|invite message is too long/i, 'err.brandTooLong'],
    [/logo path is not allowed/i, 'err.logoPath'],
    [/name is too long|contact name is missing/i, 'err.nameBad'],
    [/phone number looks wrong/i, 'err.phoneBad'],
    [/give the place a name/i, 'place.err.name'],
    [/place location is missing/i, 'place.err.location'],
    [/already have a home place/i, 'place.err.homeTaken'],
    [/already have a work place/i, 'place.err.workTaken'],
    [/saved places limit reached|emergency contacts limit reached/i, 'err.listFull'],
    [/place not found|contact not found|promo not found|alert not found|franchise not found/i, 'err.targetGone'],
    [/alert already closed/i, 'err.alertClosed'],
    [/choose the category this promo opens/i, 'err.promoCategory'],
    [/the end must be after the start/i, 'err.endBeforeStart'],
    [/emergency numbers must be/i, 'err.emergencyNumber'],
    [/limit out of range/i, 'err.limitRange'],
    [/search distances|widening|reminder minutes/i, 'err.dispatchRange'],
    [/campaign not found/i, 'err.targetGone'],
    [/invite not found/i, 'err.inviteGone'],
    [/invite already used/i, 'err.inviteUsed'],
    [/only providers can use an invite/i, 'err.inviteProviders'],
    [/say where these people agreed/i, 'err.consentMissing'],
    [/too many people at once|5000 people at most/i, 'err.tooManyPeople'],
    [/campaign is closed/i, 'err.campaignClosed'],
    [/channel is not allowed|language is not allowed|campaign name is missing|poster name is missing|list of people is not valid/i, 'err.campaignInvalid'],
    [/contact looks wrong/i, 'err.contactBad'],
    [/campaign numbers out of range/i, 'err.campaignRange'],
    [/web address for invite links is not valid/i, 'err.linkBase'],
    [/document names must be|require 8 documents|disclaimer is too long|privacy level is not allowed/i, 'err.categoryInvalid'],
    [/category not found/i, 'err.targetGone'],
    [/only providers can send documents|only vendors can set a shop image/i, 'err.providersOnly'],
    [/this document is not required/i, 'err.docNotRequired'],
    [/document not found/i, 'err.targetGone'],
    [/document was already reviewed/i, 'err.docReviewed'],
    [/say why the document was rejected/i, 'err.docReason'],
    [/image kind is not allowed/i, 'err.imageKind'],
    [/this is a Pro feature/i, 'err.proFeature'],
    [/this account cannot join a shop|already has a shop, so it cannot join another|already work for a shop/i, 'err.cannotJoinShop'],
    [/shop staff list .*is full/i, 'err.staffFull'],
    [/invitation is not valid any more|invitation not found/i, 'err.inviteGone'],
    [/not your customer yet/i, 'err.notCustomer'],
    [/reminded this person recently/i, 'err.remindedRecently'],
    [/this person cannot be reminded/i, 'err.cannotRemind'],
    [/that colour is not allowed/i, 'err.colourNotAllowed'],
    [/only providers (can see|can send|can set|have)/i, 'err.providersOnly'],
    [/this is not your chat/i, 'err.notYourChat'],
    [/only the Master can (change the beta settings|see the beta numbers)/i, 'err.betaSettings'],
    [/the reward text is too long|targets cannot be negative/i, 'err.betaValues'],
    [/only the Master can (change|see) the billing (settings|report)/i, 'err.betaSettings'],
    [/only franchise staff have a franchise plan/i, 'err.billingFranchise'],
    [/franchise plan payment is overdue/i, 'err.franchiseOverdue'],
    [/the day counts must grow/i, 'err.unpaidRule'],
    [/price must be more than zero|currency must be three|Stripe price id looks wrong|billing needs a price|fee plan not found/i, 'err.billingValues'],
    [/turn off "Everyone has Pro"/i, 'err.billingEveryonePro'],
    [/only providers have a plan/i, 'err.billingProviders'],
    [/not for sale right now|billing is not set up/i, 'err.billingUnavailable'],
    [/already have Pro|no subscription to manage/i, 'err.billingState'],
    [/add this shop to your favourites first/i, 'err.favouriteFirst'],
    [/place not found|category not found/i, 'err.alertTarget'],
    [/the distance must be between/i, 'err.alertDistance'],
    [/up to 10 place alerts/i, 'err.alertLimit'],
    [/Pro end date must be|boost must be 0 to 50|colours look like|give 1 to 12 colours|choose whether everyone is Pro/i, 'err.proSettings'],
    [/^not allowed$/i, 'err.noAccess'],
  ];
  const missing = /shop is not ready: add your (.+)/i.exec(message);
  if (missing?.[1]) return translate('err.shopMissing', { what: missingItem(missing[1]) });
  const overlap = /territory overlaps the territory of (.+)/i.exec(message);
  if (overlap?.[1]) return translate('err.territoryOverlap', { name: overlap[1] });
  const hit = rules.find(([re]) => re.test(message));
  return translate(hit ? hit[1] : 'err.generic');
};

/** "Fri 11 Dec, 10:00" in the vendor's time zone, or null for an order with no booked time. */
export const formatOrderTime = (order: Pick<OrderView, 'bookedStartMs' | 'timeZone'>): string | null =>
  order.bookedStartMs === null ? null : formatLocalDateTime(order.bookedStartMs, utcOffsetMinutes(order.timeZone, order.bookedStartMs));

/** The vendor can add an extra charge while the job is active (matches enforce_extra_rules in 0003). */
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
