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
    id: z.string().uuid(), status: OrderStatusSchema, created_at: z.string(), ready_at: z.string().nullable(), fulfilment: z.enum(fulfilments),
    driver_id: z.string().uuid().nullable(), collect_minor: z.number().int().nullable(), currency: z.string().length(3),
    items: z.array(z.object({ title: z.string(), quantity: z.number().int(), choices: z.array(z.string()) })),
  })),
}).nullable();

/** The four lists of the app, in the order an order goes through them. */
export const storeLists = ['new', 'preparing', 'ready', 'on_my_way'] as const;
export type StoreList = (typeof storeLists)[number];
export const storeListLabel: Readonly<Record<StoreList, TranslationKey>> = { new: 'store.new', preparing: 'store.preparing', ready: 'order.status.ready', on_my_way: 'action.onMyWay' };

export type StoreItemView = { title: string; quantity: number; choices: string };
export type StoreOrderView = {
  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
};
export type StoreDriverView = { driverId: string; name: string | null; phone: string | null; openJobs: number };
export type StoreBoardView = { shopName: string; kitchen: boolean; isVendor: boolean; drivers: StoreDriverView[]; orders: StoreOrderView[] };

/** New until someone answers it, Preparing until it is marked Ready. A pickup stays in Ready until it is handed over; a delivery moves to On my way when it leaves. */
export const storeListOf = (order: { status: OrderStatus; ready: boolean; fulfilment: Fulfilment }): StoreList => {
  if (order.status === 'requested') return 'new';
  if (order.status === 'accepted') return order.ready ? 'ready' : 'preparing';
  return order.fulfilment === 'pickup' ? 'ready' : 'on_my_way';
};

export const toStoreBoard = (row: z.infer<typeof StoreBoardRowSchema>): StoreBoardView | null => (row === null ? null : {
  shopName: row.shop_name, kitchen: row.kitchen, isVendor: row.is_vendor,
  drivers: row.drivers.map((d) => ({ driverId: d.driver_id, name: d.name, phone: d.phone, openJobs: d.open_jobs })),
  orders: row.orders.map((o) => ({
    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
    createdAtMs: Date.parse(o.created_at), driverId: o.driver_id, collectMinor: o.collect_minor, currency: o.currency,
    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
  })),
});

/** Whole minutes since the order was placed, never below zero (the tablet's clock may be behind). */
export const minutesWaiting = (order: Pick<StoreOrderView, 'createdAtMs'>, nowMs: number): number => Math.max(0, Math.floor((nowMs - order.createdAtMs) / 60_000));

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
