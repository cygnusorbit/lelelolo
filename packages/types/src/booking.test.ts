import { describe, expect, it } from 'vitest';
import {
  PlaceOrderInputSchema, bookableStarts, bookingDurationMinutes, formatMoney, formatLocalTime, friendlyOrderError, localMidnightMs,
  placeOrderRpcArgs, formatOrderTime, canProposeExtra, sortOrdersForInbox, formatDay, formatLocalDateTime, toOrderView, utcOffsetMinutes, ScheduleSlotSchema, upcomingDays, vendorActions, weekdayOf, customerCanCancel, OrderRowSchema,
} from './index';

const BKK = 420;
const day = { year: 2026, month: 12, day: 11 }; // a Friday
const allDay = [{ weekday: 5, start: '08:00', end: '12:00' }];
const noon = (d: typeof day) => localMidnightMs(d, BKK) + 12 * 3_600_000;

describe('booking time slots', () => {
  it('knows the weekday and local midnight', () => {
    expect(weekdayOf(day)).toBe(5);
    expect(formatLocalTime(localMidnightMs(day, BKK) + 9.5 * 3_600_000, BKK)).toBe('09:30');
  });
  it('offers every 30 minutes that still fits before closing', () => {
    const s = bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 60, busy: [], nowMs: 0 });
    expect(s.map((t) => formatLocalTime(t, BKK))).toEqual(['08:00', '08:30', '09:00', '09:30', '10:00', '10:30', '11:00']);
  });
  it('hides booked slots but keeps back-to-back ones', () => {
    const busy = [{ startMs: localMidnightMs(day, BKK) + 9 * 3_600_000, endMs: localMidnightMs(day, BKK) + 10 * 3_600_000 }];
    const s = bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 60, busy, nowMs: 0 }).map((t) => formatLocalTime(t, BKK));
    expect(s).toEqual(['08:00', '10:00', '10:30', '11:00']);
  });
  it('hides times that have passed', () => {
    const now = localMidnightMs(day, BKK) + 10 * 3_600_000;
    const s = bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 60, busy: [], nowMs: now }).map((t) => formatLocalTime(t, BKK));
    expect(s).toEqual(['10:30', '11:00']);
  });
  it('nothing on a day the provider does not work, or when the job is longer than the day', () => {
    expect(bookableStarts({ schedule: allDay, day: { year: 2026, month: 12, day: 12 }, utcOffsetMinutes: BKK, durationMinutes: 60, busy: [], nowMs: 0 })).toEqual([]);
    expect(bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 300, busy: [], nowMs: 0 })).toEqual([]);
    expect(bookableStarts({ schedule: allDay, day, utcOffsetMinutes: BKK, durationMinutes: 0, busy: [], nowMs: 0 })).toEqual([]);
  });
  it('adds up durations with the 60 minute default', () => {
    expect(bookingDurationMinutes([{ durationMinutes: 90, quantity: 1 }, { quantity: 2 }])).toBe(210);
    // Products take none of the vendor's time.
    expect(bookingDurationMinutes([{ type: 'service', durationMinutes: 45, quantity: 1 }, { type: 'product', quantity: 3 }])).toBe(45);
    expect(bookingDurationMinutes([{ type: 'product', quantity: 3 }])).toBe(0);
  });
  it('lists the next days in local time', () => {
    const days = upcomingDays(noon(day), BKK, 3);
    expect(days).toEqual([{ year: 2026, month: 12, day: 11 }, { year: 2026, month: 12, day: 12 }, { year: 2026, month: 12, day: 13 }]);
    const lateUtc = Date.UTC(2026, 11, 10, 18, 0); // 01:00 on the 11th in Bangkok
    expect(upcomingDays(lateUtc, BKK, 1)[0]).toEqual(day);
  });
});

describe('placing an order from the app', () => {
  const vendorId = '123e4567-e89b-12d3-a456-426614174000';
  const offerId = '223e4567-e89b-12d3-a456-426614174000';
  it('sends ids and quantities but never a price', () => {
    const input = PlaceOrderInputSchema.parse({ vendorId, items: [{ offerId, quantity: 2 }], startMs: Date.UTC(2026, 11, 11, 3), paymentMethod: 'promptpay' });
    const args = placeOrderRpcArgs(input);
    expect(args).toEqual({ p_vendor: vendorId, p_items: [{ offer_id: offerId, quantity: 2 }], p_start: '2026-12-11T03:00:00.000Z', p_payment: 'promptpay', p_delivery_fee: 0, p_lat: null, p_lng: null, p_fulfilment: 'at_my_place', p_coupon: null });
    expect(JSON.stringify(args)).not.toMatch(/price/i);
  });
  it('rejects an empty cart, bad quantity and unknown payment', () => {
    expect(PlaceOrderInputSchema.safeParse({ vendorId, items: [], startMs: null, paymentMethod: 'cash' }).success).toBe(false);
    expect(PlaceOrderInputSchema.safeParse({ vendorId, items: [{ offerId, quantity: 0 }], startMs: null, paymentMethod: 'cash' }).success).toBe(false);
    expect(PlaceOrderInputSchema.safeParse({ vendorId, items: [{ offerId, quantity: 1 }], startMs: null, paymentMethod: 'bitcoin' }).success).toBe(false);
  });
});

describe('order view helpers', () => {
  it('total is locked price plus approved extras', () => {
    const row = OrderRowSchema.parse({
      id: '123e4567-e89b-12d3-a456-426614174000', vendor_id: '223e4567-e89b-12d3-a456-426614174000', customer_id: '323e4567-e89b-12d3-a456-426614174000',
      status: 'accepted', locked_price_minor: 30000, approved_extras_minor: 5000, payment_method: 'cash', booked_start: '2026-12-11T03:00:00Z', booked_end: null, proof_photo_count: 0, created_at: '2026-12-10T10:00:00Z',
    });
    expect(toOrderView(row)).toMatchObject({ totalMinor: 35000, bookedStartMs: Date.UTC(2026, 11, 11, 3), bookedEndMs: null });
  });
  it('formats baht', () => {
    expect(formatMoney(30000, 'THB')).toBe('฿300');
    expect(formatMoney(123456789, 'THB')).toBe('฿1,234,567.89');
    expect(formatMoney(5, 'THB')).toBe('฿0.05');
    expect(formatMoney(-150, 'THB')).toBe('-฿1.50');
  });
  it('vendor actions follow the order rules and need a proof photo to finish', () => {
    expect(vendorActions('requested', 0).map((a) => a.to)).toEqual(['accepted', 'cancelled']);
    expect(vendorActions('started', 0)[0]).toMatchObject({ to: 'done', blockedReason: 'Add a proof photo first' });
    expect(vendorActions('started', 1)[0]?.blockedReason).toBeUndefined();
    expect(vendorActions('done', 1)).toEqual([]);
    expect(vendorActions('cancelled', 0)).toEqual([]);
  });
  it('customers can cancel until the job is finished', () => {
    expect(customerCanCancel('requested')).toBe(true);
    expect(customerCanCancel('started')).toBe(true);
    expect(customerCanCancel('done')).toBe(false);
  });
  it('turns database errors into plain words and hides unknown ones', () => {
    expect(friendlyOrderError('that time slot is already booked')).toMatch(/pick another time/);
    expect(friendlyOrderError('the provider is not working at that time')).toMatch(/inside their hours/);
    expect(friendlyOrderError('connection to server at "10.0.0.1" failed')).toBe('Something went wrong. Please try again');
  });
});

describe('time zones', () => {
  it('reads the offset from the zone name', () => {
    const at = Date.UTC(2026, 11, 10, 12);
    expect(utcOffsetMinutes('Asia/Bangkok', at)).toBe(420);
    expect(utcOffsetMinutes('UTC', at)).toBe(0);
    expect(utcOffsetMinutes('America/New_York', at)).toBe(-300);
    expect(utcOffsetMinutes('America/New_York', Date.UTC(2026, 6, 10, 12))).toBe(-240);
  });
  it('validates a stored weekly schedule', () => {
    expect(ScheduleSlotSchema.safeParse({ weekday: 1, start: '08:00', end: '17:30' }).success).toBe(true);
    expect(ScheduleSlotSchema.safeParse({ weekday: 7, start: '08:00', end: '17:30' }).success).toBe(false);
    expect(ScheduleSlotSchema.safeParse({ weekday: 1, start: '8am', end: '17:30' }).success).toBe(false);
  });
});

describe('day and time labels', () => {
  it('formats days and instants in local time', () => {
    expect(formatDay({ year: 2026, month: 12, day: 11 })).toBe('Fri 11 Dec');
    expect(formatLocalDateTime(Date.UTC(2026, 11, 11, 3, 30), 420)).toBe('Fri 11 Dec, 10:30');
    expect(formatLocalDateTime(Date.UTC(2026, 11, 11, 20, 0), 420)).toBe('Sat 12 Dec, 03:00');
  });
});

describe('order list helpers', () => {
  const view = (over: Partial<ReturnType<typeof toOrderView>>) => ({ id: 'x', vendorId: 'v', customerId: 'c', status: 'requested', lockedPriceMinor: 0, approvedExtrasMinor: 0, totalMinor: 0, paymentMethod: 'cash', bookedStartMs: null, bookedEndMs: null, proofPhotoCount: 0, createdAtMs: 0, timeZone: 'Asia/Bangkok', cancelReason: null, rescheduleCount: 0, completionConfirmed: false, completionMethod: null, vendorMarkedPaid: false, paymentConfirmed: false, ...over }) as ReturnType<typeof toOrderView>;
  it('shows the booked time in the provider time zone', () => {
    expect(formatOrderTime(view({ bookedStartMs: Date.UTC(2026, 11, 11, 3) }))).toBe('Fri 11 Dec, 10:00');
    expect(formatOrderTime(view({ bookedStartMs: Date.UTC(2026, 11, 11, 3), timeZone: 'UTC' }))).toBe('Fri 11 Dec, 03:00');
    expect(formatOrderTime(view({}))).toBeNull();
  });
  it('extras only while the job is active', () => {
    expect(['requested', 'accepted', 'on_the_way', 'arrived', 'started', 'done', 'cancelled'].map((s) => canProposeExtra(s as 'done'))).toEqual([false, true, true, true, true, false, false]);
  });
  it('sorts open jobs by time, then finished ones newest first', () => {
    const list = [
      view({ id: 'done-old', status: 'done', createdAtMs: 1 }), view({ id: 'later', bookedStartMs: 500 }),
      view({ id: 'done-new', status: 'cancelled', createdAtMs: 9 }), view({ id: 'soon', bookedStartMs: 100 }), view({ id: 'asap', createdAtMs: 300 }),
    ];
    expect(sortOrdersForInbox(list).map((o) => o.id)).toEqual(['soon', 'asap', 'later', 'done-new', 'done-old']);
  });
});
