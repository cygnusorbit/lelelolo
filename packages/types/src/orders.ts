import { z } from 'zod';

export const orderStatuses = ['requested', 'accepted', 'on_the_way', 'arrived', 'started', 'done', 'cancelled'] as const;
export const OrderStatusSchema = z.enum(orderStatuses);
export type OrderStatus = z.infer<typeof OrderStatusSchema>;

const transitions: Readonly<Record<OrderStatus, readonly OrderStatus[]>> = {
  requested: ['accepted', 'cancelled'],
  accepted: ['on_the_way', 'started', 'cancelled'],
  on_the_way: ['arrived', 'cancelled'],
  arrived: ['started', 'cancelled'],
  started: ['done', 'cancelled'],
  done: [],
  cancelled: [],
};

export const canTransition = (from: OrderStatus, to: OrderStatus): boolean => transitions[from].includes(to);

export const isTerminal = (status: OrderStatus): boolean => transitions[status].length === 0;

/** Vendor location may be shared with the customer only between On my way and Arrived (anti-goal). */
export const isVendorLocationShareable = (status: OrderStatus): boolean => status === 'on_the_way';

/** Closing a job needs proof (before/after or delivery photo). */
export const canMarkDone = (proofPhotoCount: number): boolean => proofPhotoCount >= 1;

export type OrderItem = { priceMinor: number; quantity: number };

/** Price lock: total = items + customer-approved extras only. */
export const orderTotalMinor = (items: readonly OrderItem[], approvedExtrasMinor: readonly number[] = []): number => {
  const itemsTotal = items.reduce((sum, i) => sum + i.priceMinor * i.quantity, 0);
  return itemsTotal + approvedExtrasMinor.reduce((s, e) => s + e, 0);
};
