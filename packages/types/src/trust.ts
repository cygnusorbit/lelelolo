import { z } from 'zod';
import type { OrderView } from './orderView';

export const MAX_RESCHEDULES = 2;

/** Free rescheduling: a booked, not-yet-started order, outside the franchise's window, at most twice. The database decides again. */
export const canReschedule = (order: OrderView, nowMs: number, windowMinutes: number): boolean =>
  order.bookedStartMs !== null && (order.status === 'requested' || order.status === 'accepted')
  && order.rescheduleCount < MAX_RESCHEDULES && order.bookedStartMs - nowMs >= windowMinutes * 60_000;

/** The customer may report that the vendor did not come, once the grace time after the booked start has passed. */
export const canReportNoShow = (order: OrderView, nowMs: number, graceMinutes: number): boolean =>
  order.bookedStartMs !== null && (order.status === 'accepted' || order.status === 'on_the_way') && nowMs >= order.bookedStartMs + graceMinutes * 60_000;

/** Whether the job is at a point where it can be confirmed or paid for. */
export const jobStarted = (order: OrderView): boolean => order.status === 'started' || order.status === 'done';

/** A pickup that is Ready: the customer shows the code at the counter, but cannot confirm the job yet. */
export const showsCodeAtCounter = (order: OrderView): boolean => order.ready && order.fulfilment === 'pickup';

export type PaymentStep = 'none' | 'vendorMarks' | 'customerConfirms' | 'settled';
export const paymentStep = (order: OrderView): PaymentStep => {
  if (!jobStarted(order)) return 'none';
  if (!order.vendorMarkedPaid) return 'vendorMarks';
  return order.paymentConfirmed ? 'settled' : 'customerConfirms';
};

export const ReliabilityRowSchema = z.object({ vendor_id: z.string().uuid(), done_count: z.number().int(), strike_count: z.number().int(), score: z.number().int().nullable() });
export type Reliability = { vendorId: string; doneCount: number; strikeCount: number; score: number | null };
export const toReliability = (row: z.infer<typeof ReliabilityRowSchema>): Reliability => ({ vendorId: row.vendor_id, doneCount: row.done_count, strikeCount: row.strike_count, score: row.score });

export const CodeRowSchema = z.object({ code: z.string().regex(/^[0-9]{4}$/) });
export const isCompletionCode = (text: string): boolean => /^[0-9]{4}$/.test(text.trim());

/** The franchise's rules as the apps need them. */
export const OrderRulesRowSchema = z.object({ reschedule_window_minutes: z.number().int(), no_show_grace_minutes: z.number().int(), late_cancel_minutes: z.number().int() });
export type OrderRules = { rescheduleWindowMinutes: number; noShowGraceMinutes: number; lateCancelMinutes: number };
export const defaultOrderRules: OrderRules = { rescheduleWindowMinutes: 120, noShowGraceMinutes: 30, lateCancelMinutes: 120 };
export const toOrderRules = (row: z.infer<typeof OrderRulesRowSchema>): OrderRules => ({ rescheduleWindowMinutes: row.reschedule_window_minutes, noShowGraceMinutes: row.no_show_grace_minutes, lateCancelMinutes: row.late_cancel_minutes });
