import { describe, expect, it } from 'vitest';
import { canReportNoShow, canReschedule, isCompletionCode, paymentStep, toOrderView, OrderRowSchema } from './index';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const MIN = 60_000;
const order = (over: Record<string, unknown> = {}) => toOrderView(OrderRowSchema.parse({
  id: ID, vendor_id: ID, customer_id: ID, status: 'accepted', locked_price_minor: 100, approved_extras_minor: 0, payment_method: 'cash',
  booked_start: new Date(10_000 * MIN).toISOString(), booked_end: new Date(10_060 * MIN).toISOString(), proof_photo_count: 0, created_at: '2026-12-11T00:00:00Z', ...over,
}));

describe('trust helpers', () => {
  it('reads orders from before the trust columns existed', () => {
    expect(order()).toMatchObject({ rescheduleCount: 0, completionConfirmed: false, vendorMarkedPaid: false, paymentConfirmed: false, cancelReason: null, completionMethod: null });
  });
  it('rescheduling needs a booking, an early enough time, and fewer than two changes', () => {
    const o = order();
    expect(canReschedule(o, 10_000 * MIN - 121 * MIN, 120)).toBe(true);
    expect(canReschedule(o, 10_000 * MIN - 119 * MIN, 120)).toBe(false);
    expect(canReschedule(order({ reschedule_count: 2 }), 0, 120)).toBe(false);
    expect(canReschedule(order({ booked_start: null, booked_end: null }), 0, 120)).toBe(false);
    expect(canReschedule(order({ status: 'on_the_way' }), 0, 120)).toBe(false);
  });
  it('a no-show can be reported only after the grace time', () => {
    expect(canReportNoShow(order(), 10_000 * MIN + 29 * MIN, 30)).toBe(false);
    expect(canReportNoShow(order(), 10_000 * MIN + 30 * MIN, 30)).toBe(true);
    expect(canReportNoShow(order({ status: 'started' }), 10_000 * MIN + 90 * MIN, 30)).toBe(false);
  });
  it('payment goes provider first, then customer', () => {
    expect(paymentStep(order())).toBe('none');
    expect(paymentStep(order({ status: 'started' }))).toBe('vendorMarks');
    expect(paymentStep(order({ status: 'started', vendor_paid_at: '2026-12-11T01:00:00Z' }))).toBe('customerConfirms');
    expect(paymentStep(order({ status: 'done', vendor_paid_at: '2026-12-11T01:00:00Z', customer_paid_confirmed_at: '2026-12-11T01:05:00Z' }))).toBe('settled');
  });
  it('checks the 4-digit code shape', () => {
    expect(isCompletionCode('0427')).toBe(true);
    expect(isCompletionCode(' 0427 ')).toBe(true);
    expect(isCompletionCode('427')).toBe(false);
    expect(isCompletionCode('12a4')).toBe(false);
  });
});
