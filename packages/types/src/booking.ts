import { activeTimeZone } from './countrySettings';
import { z } from 'zod';
import { translate, type TranslationKey } from '@lelelolo/i18n';
import { paymentMethods, type ItemType } from './domain';
import { slotsOverlap, toMinutes, type ScheduleSlot } from './availability';

/** Matches the database: a service without a duration books 60 minutes, a product books none (place_order in 0110). */
export const DEFAULT_DURATION_MINUTES = 60;
export const SLOT_STEP_MINUTES = 30;
const MS_PER_MINUTE = 60_000;

export const ScheduleSlotSchema = z.object({
  weekday: z.number().int().min(0).max(6),
  start: z.string().regex(/^\d{2}:\d{2}$/),
  end: z.string().regex(/^\d{2}:\d{2}$/),
});

/** Offset from UTC in minutes for an IANA time zone at a given instant (Asia/Bangkok = 420, America/New_York = -300 or -240). Uses the phone's own time zone data. */
export const utcOffsetMinutes = (timeZone: string, atMs: number): number => {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric',
  }).formatToParts(new Date(atMs));
  const get = (type: string): number => Number(parts.find((p) => p.type === type)?.value);
  const localAsUtc = Date.UTC(get('year'), get('month') - 1, get('day'), get('hour'), get('minute'), get('second'));
  return Math.round((localAsUtc - Math.floor(atMs / 1000) * 1000) / MS_PER_MINUTE);
};

/** "2026-12-31" to the last second of that day in the time zone, with its offset ("2026-12-31T23:59:59+07:00"). */
export const endOfLocalDayIso = (date: string, timeZone: string = activeTimeZone()): string => {
  const offset = utcOffsetMinutes(timeZone, Date.parse(`${date}T12:00:00Z`));
  const abs = Math.abs(offset);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date}T23:59:59${offset < 0 ? '-' : '+'}${pad(Math.floor(abs / 60))}:${pad(abs % 60)}`;
};

export type CalendarDay = { year: number; month: number; day: number }; // month 1-12, the vendor's local calendar date
export type TimeRange = { startMs: number; endMs: number };

export type BookableItem = { type?: ItemType; durationMinutes?: number | undefined; quantity: number };

/** Total booking length: each service's duration times its quantity. Products take none of the vendor's time. */
export const bookingDurationMinutes = (items: readonly BookableItem[]): number =>
  items.reduce((sum, i) => sum + (i.type === 'product' ? 0 : i.durationMinutes ?? DEFAULT_DURATION_MINUTES) * i.quantity, 0);

export const weekdayOf = (day: CalendarDay): number => new Date(Date.UTC(day.year, day.month - 1, day.day)).getUTCDay();

/** UTC milliseconds of local midnight, for a fixed offset from UTC in minutes (+420 for Asia/Bangkok). The database stays the authority. */
export const localMidnightMs = (day: CalendarDay, utcOffsetMinutes: number): number =>
  Date.UTC(day.year, day.month - 1, day.day) - utcOffsetMinutes * MS_PER_MINUTE;

export type BookableStartsInput = {
  schedule: readonly ScheduleSlot[];
  day: CalendarDay;
  utcOffsetMinutes: number;
  durationMinutes: number;
  busy: readonly TimeRange[];
  nowMs: number;
  stepMinutes?: number;
};

/** Start times (UTC ms) a customer can pick on one day: inside the weekly hours, in the future, and not overlapping a booked slot. */
export const bookableStarts = (input: BookableStartsInput): number[] => {
  const { schedule, day, utcOffsetMinutes, durationMinutes, busy, nowMs, stepMinutes = SLOT_STEP_MINUTES } = input;
  if (durationMinutes <= 0 || stepMinutes <= 0) return [];
  const midnight = localMidnightMs(day, utcOffsetMinutes);
  const found = new Set<number>();
  for (const slot of schedule) {
    if (slot.weekday !== weekdayOf(day)) continue;
    const open = toMinutes(slot.start);
    const close = toMinutes(slot.end);
    for (let t = open; t + durationMinutes <= close; t += stepMinutes) {
      const startMs = midnight + t * MS_PER_MINUTE;
      const endMs = startMs + durationMinutes * MS_PER_MINUTE;
      if (startMs <= nowMs) continue;
      if (busy.some((b) => slotsOverlap({ start: startMs, end: endMs }, { start: b.startMs, end: b.endMs }))) continue;
      found.add(startMs);
    }
  }
  return [...found].sort((a, b) => a - b);
};

/** "HH:MM" of a UTC instant in the vendor's local time. */
export const formatLocalTime = (ms: number, utcOffsetMinutes: number): string => {
  const d = new Date(ms + utcOffsetMinutes * MS_PER_MINUTE);
  return `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`;
};


/** "Fri 11 Dec" for a calendar day. */
export const formatDay = (day: CalendarDay): string => `${translate(`date.weekday.${weekdayOf(day)}` as TranslationKey)} ${day.day} ${translate(`date.month.${day.month}` as TranslationKey)}`;

/** "Fri 11 Dec, 10:00" for an instant, in the vendor's local time. */
export const formatLocalDateTime = (ms: number, utcOffsetMinutes: number): string => {
  const d = new Date(ms + utcOffsetMinutes * MS_PER_MINUTE);
  const day = { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
  return `${formatDay(day)}, ${formatLocalTime(ms, utcOffsetMinutes)}`;
};

/** The next `count` local calendar days starting from the day that contains nowMs. */
export const upcomingDays = (nowMs: number, utcOffsetMinutes: number, count: number): CalendarDay[] => {
  const local = new Date(nowMs + utcOffsetMinutes * MS_PER_MINUTE);
  const base = Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate());
  return Array.from({ length: count }, (_, i) => {
    const d = new Date(base + i * 86_400_000);
    return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, day: d.getUTCDate() };
  });
};

// ----- What the app sends to the place_order function -----
export const PlaceOrderInputSchema = z.object({
  vendorId: z.string().uuid(),
  items: z.array(z.object({ offerId: z.string().uuid(), quantity: z.number().int().min(1).max(99), choiceIds: z.array(z.string().uuid()).max(100).default([]) })).min(1, 'validation.chooseOne').max(20),
  startMs: z.number().int().positive().nullable(),
  paymentMethod: z.enum(paymentMethods),
  location: z.object({ lat: z.number().min(-90).max(90), lng: z.number().min(-180).max(180) }).nullable().default(null),
  fulfilment: z.enum(['at_my_place', 'pickup', 'delivery']).default('at_my_place'),
  coupon: z.string().trim().max(16).nullable().default(null),
  /** The delivery fee the customer saw. The server works it out again and refuses the order when it is not the same. */
  deliveryFeeMinor: z.number().int().nonnegative().default(0),
});
export type PlaceOrderInput = z.input<typeof PlaceOrderInputSchema>;

/** Arguments for supabase.rpc('place_order', ...). The app never sends a price: the server computes it. */
export const placeOrderRpcArgs = (input: z.infer<typeof PlaceOrderInputSchema>) => ({
  p_vendor: input.vendorId,
  p_items: input.items.map((i) => ({ offer_id: i.offerId, quantity: i.quantity, ...(i.choiceIds.length > 0 ? { choices: i.choiceIds } : {}) })),
  p_start: input.startMs === null ? null : new Date(input.startMs).toISOString(),
  p_payment: input.paymentMethod,
  p_lat: input.location?.lat ?? null,
  p_lng: input.location?.lng ?? null,
  p_fulfilment: input.fulfilment,
  p_delivery_fee: input.deliveryFeeMinor,
  p_coupon: input.coupon === null || input.coupon === '' ? null : input.coupon,
});
