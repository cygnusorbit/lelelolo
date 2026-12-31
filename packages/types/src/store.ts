import { z } from 'zod';
import type { TranslationKey } from '@lelelolo/i18n';
import { fulfilments, type Fulfilment } from './shopfront';
import { OrderStatusSchema, type OrderStatus } from './orders';

// Kitchen / BackStore (migration 0113). The database sends no prices and no customer data; `collectMinor` is set only on a pickup paid in cash.

export const StoreBoardRowSchema = z.object({
  shop_name: z.string(),
  kitchen: z.boolean(),
  is_vendor: z.boolean(),
  drivers: z.array(z.object({ driver_id: z.string().uuid(), name: z.string().nullable(), phone: z.string().nullable(), open_jobs: z.number().int() })),
  orders: z.array(z.object({
    id: z.string().uuid(), status: OrderStatusSchema, created_at: z.string(), ready_at: z.string().nullable(), declined_at: z.string().nullable().optional(), fulfilment: z.enum(fulfilments),
    driver_id: z.string().uuid().nullable(), collect_minor: z.number().int().nullable(), currency: z.string().length(3),
    items: z.array(z.object({ title: z.string(), quantity: z.number().int(), choices: z.array(z.string()) })),
  })),
}).nullable();

/** The lists of the app: the four an order goes through, then the ones the shop declined in the last 24 hours (migration 0114). */
export const storeLists = ['new', 'preparing', 'ready', 'on_my_way', 'declined'] as const;
export type StoreList = (typeof storeLists)[number];
export const storeListLabel: Readonly<Record<StoreList, TranslationKey>> = { new: 'store.new', preparing: 'store.preparing', ready: 'order.status.ready', on_my_way: 'action.onMyWay', declined: 'store.declined' };

export type StoreItemView = { title: string; quantity: number; choices: string };
export type StoreOrderView = {
  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number; declinedAtMs: number | null;
  /** Place in the queue: 1 is the oldest order that is not Ready yet. Null once it is Ready, on its way or declined. */
  queue: number | null;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
};
export type StoreDriverView = { driverId: string; name: string | null; phone: string | null; openJobs: number };
export type StoreBoardView = { shopName: string; kitchen: boolean; isVendor: boolean; drivers: StoreDriverView[]; orders: StoreOrderView[] };

/** New until someone answers it, Preparing until it is marked Ready. A pickup stays in Ready until it is handed over; a delivery moves to On my way when it leaves. */
export const storeListOf = (order: { status: OrderStatus; ready: boolean; fulfilment: Fulfilment }): StoreList => {
  if (order.status === 'requested') return 'new';
  if (order.status === 'cancelled') return 'declined';
  if (order.status === 'accepted') return order.ready ? 'ready' : 'preparing';
  return order.fulfilment === 'pickup' ? 'ready' : 'on_my_way';
};

/** Oldest first; two orders of the same moment keep one fixed order, so they never swap places on the screen. Then every order still to be made gets its number. */
const inQueue = (orders: readonly Omit<StoreOrderView, 'queue'>[]): StoreOrderView[] => {
  let last = 0;
  return [...orders]
    .sort((a, b) => a.createdAtMs - b.createdAtMs || (a.id < b.id ? -1 : 1))
    .map((o) => ({ ...o, queue: o.list === 'new' || o.list === 'preparing' ? (last += 1) : null }));
};

export const toStoreBoard = (row: z.infer<typeof StoreBoardRowSchema>): StoreBoardView | null => (row === null ? null : {
  shopName: row.shop_name, kitchen: row.kitchen, isVendor: row.is_vendor,
  drivers: row.drivers.map((d) => ({ driverId: d.driver_id, name: d.name, phone: d.phone, openJobs: d.open_jobs })),
  orders: inQueue(row.orders.map((o) => ({
    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
    createdAtMs: Date.parse(o.created_at), declinedAtMs: o.declined_at ? Date.parse(o.declined_at) : null, driverId: o.driver_id, collectMinor: o.collect_minor, currency: o.currency,
    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
  }))),
});

/** What the person at the tablet chose for one list (tapping its title), and the orders that were in it at that moment. */
export type ListTap = { open: boolean; ids: readonly string[] };
/** Is a list open? By itself a list with orders is open, an empty one is closed, and Declined is always closed. A tap wins until the list
 * becomes empty or stops being empty; a list closed by hand also opens again when another order arrives in it, so nobody misses it. */
export const isListOpen = (list: StoreList, ids: readonly string[], tap?: ListTap): boolean => {
  const byItself = list !== 'declined' && ids.length > 0;
  if (!tap || (tap.ids.length === 0) !== (ids.length === 0)) return byItself;
  if (tap.open || list === 'declined') return tap.open;
  return ids.some((id) => !tap.ids.includes(id));
};

/** Whole minutes since a moment, never below zero (the tablet's clock may be behind). */
export const minutesSince = (thenMs: number, nowMs: number): number => Math.max(0, Math.floor((nowMs - thenMs) / 60_000));

// ----- Shop staff, for the vendor -----
export const ShopStaffRowSchema = z.object({
  staff: z.array(z.object({ staff_id: z.string().uuid(), name: z.string().nullable(), phone: z.string().nullable(), joined_at: z.string() })),
  invites: z.array(z.object({ id: z.string().uuid(), phone: z.string(), expires_at: z.string() })),
});
export type ShopStaffView = { staff: { staffId: string; name: string | null; phone: string | null; joinedAt: string }[]; invites: { id: string; phone: string; expiresAt: string }[] };
export const toShopStaffView = (row: z.infer<typeof ShopStaffRowSchema>): ShopStaffView => ({
  staff: row.staff.map((s) => ({ staffId: s.staff_id, name: s.name, phone: s.phone, joinedAt: s.joined_at })),
  invites: row.invites.map((i) => ({ id: i.id, phone: i.phone, expiresAt: i.expires_at })),
});
export const ShopInviteRowSchema = z.object({ id: z.string().uuid(), shop_name: z.string() });
export type ShopInviteView = { id: string; shopName: string };
export const toShopInvite = (row: z.infer<typeof ShopInviteRowSchema>): ShopInviteView => ({ id: row.id, shopName: row.shop_name });
