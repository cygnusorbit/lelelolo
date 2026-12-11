import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const one = async <T,>(sql: string): Promise<T> => (await db.query<T>(sql)).rows[0] as T;
const coins = async (user: string): Promise<number> => Number((await one<{ s: string }>(`select coalesce(sum(amount),0) as s from token_ledger where user_id = '${user}'`)).s);
/** A day-time 3 days ahead in Bangkok (inside the 08:00-20:00 working hours the seed gives every provider). */
const FUTURE = (hour: number, days = 3) => `((date_trunc('day', now() at time zone 'Asia/Bangkok') + interval '${days} days ${hour} hours') at time zone 'Asia/Bangkok')`;
const setOrder = (sets: string) => su(`update orders set ${sets} where id = '${ID.orderA}'`);
const startJob = async () => { await setOrder(`status = 'accepted'`); await setOrder(`status = 'started'`); };
const book = (startSql: string, status = 'accepted') => setOrder(`booked_start = ${startSql}, booked_end = ${startSql} + interval '1 hour', status = '${status}'`);

beforeEach(async () => { db = await makeDb(); });

describe('completion code and confirmation', () => {
  it('only the customer can read the 4-digit code', async () => {
    expect((await as<{ code: string }>(db, ID.custA, `select code from order_completion_codes where order_id = '${ID.orderA}'`))[0]?.code).toMatch(/^[0-9]{4}$/);
    expect(await as(db, ID.vendorA, `select code from order_completion_codes`)).toHaveLength(0);
    expect(await as(db, ID.custA2, `select code from order_completion_codes`)).toHaveLength(0);
  });
  it('the provider needs the right code; the customer can confirm without one', async () => {
    await startJob();
    const code = (await one<{ code: string }>(`select code from order_completion_codes where order_id = '${ID.orderA}'`)).code;
    const wrong = code === '0000' ? '1111' : '0000';
    expect(await errorOf(db, ID.vendorA, `select public.confirm_completion('${ID.orderA}', '${wrong}')`)).toMatch(/wrong code/);
    expect(await errorOf(db, ID.vendorA, `select public.confirm_completion('${ID.orderA}')`)).toMatch(/wrong code/);
    expect(await errorOf(db, ID.vendorA, `select public.confirm_completion('${ID.orderA}', '${code}')`)).toBeNull();
    expect(await one(`select completion_method from orders where id = '${ID.orderA}'`)).toEqual({ completion_method: 'code' });
  });
  it('the customer confirms "Job done", strangers cannot, and it needs a started job', async () => {
    expect(await errorOf(db, ID.custA, `select public.confirm_completion('${ID.orderA}')`)).toMatch(/not started/);
    await startJob();
    expect(await errorOf(db, ID.custA2, `select public.confirm_completion('${ID.orderA}')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select public.confirm_completion('${ID.orderA}')`)).toBeNull();
    expect(await one(`select completion_method from orders where id = '${ID.orderA}'`)).toEqual({ completion_method: 'customer' });
    expect(await errorOf(db, ID.custA, `select public.confirm_completion('${ID.orderA}')`)).toBeNull(); // asking twice is harmless
  });
  it('nobody can write the new columns directly', async () => {
    await startJob();
    for (const set of [`completion_confirmed_at = now()`, `vendor_paid_at = now()`, `customer_paid_confirmed_at = now()`, `reschedule_count = 1`, `cancel_reason = 'customer'`]) {
      expect(await errorOf(db, ID.vendorA, `update orders set ${set} where id = '${ID.orderA}'`)).toMatch(/order details are fixed/);
      expect(await errorOf(db, ID.custA, `update orders set ${set} where id = '${ID.orderA}'`)).toMatch(/order details are fixed/);
    }
  });
});

describe('payment', () => {
  it('the provider marks paid first, then the customer confirms', async () => {
    await startJob();
    expect(await errorOf(db, ID.custA, `select public.confirm_payment('${ID.orderA}')`)).toMatch(/not marked this paid/);
    expect(await errorOf(db, ID.custA, `select public.mark_paid('${ID.orderA}')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, `select public.mark_paid('${ID.orderA}')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA2, `select public.mark_paid('${ID.orderA}')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select public.confirm_payment('${ID.orderA}')`)).toBeNull();
    const row = await one<{ vendor_paid_at: string | null; customer_paid_confirmed_at: string | null }>(`select vendor_paid_at, customer_paid_confirmed_at from orders where id = '${ID.orderA}'`);
    expect(row.vendor_paid_at).not.toBeNull();
    expect(row.customer_paid_confirmed_at).not.toBeNull();
  });
  it('cannot be marked paid before the job starts', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.mark_paid('${ID.orderA}')`)).toMatch(/not started/);
  });
});

describe('rescheduling', () => {
  it('moves the booking, keeps its length, counts it and tells the provider', async () => {
    await book(FUTURE(10));
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toBeNull();
    const row = await one<{ n: number; mins: string }>(`select reschedule_count as n, extract(epoch from booked_end - booked_start)/60 as mins from orders where id = '${ID.orderA}'`);
    expect(row.n).toBe(1);
    expect(Number(row.mins)).toBe(60);
    expect((await as(db, ID.vendorA, `select title from notifications where title = 'Booking time changed'`))).toHaveLength(1);
  });
  it('allows two changes, not three', async () => {
    await book(FUTURE(10));
    await as(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(11)})`);
    await as(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(12)})`);
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(13)})`)).toMatch(/only twice/);
  });
  it('is refused inside the window, after it started, for other people and for orders without a time', async () => {
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toMatch(/only bookings with a time/);
    await book(`now() + interval '30 minutes'`);
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toMatch(/too late/);
    await book(FUTURE(10), 'accepted');
    expect(await errorOf(db, ID.custA2, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toMatch(/not allowed/);
    await setOrder(`status = 'on_the_way'`);
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toMatch(/no longer be changed/);
  });
  it('the window is the franchise\'s to change', async () => {
    await book(`now() + interval '30 minutes'`);
    await as(db, ID.staffA, `select public.set_order_rules('${ID.fA}', 10, 30, 120)`);
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(14)})`)).toBeNull();
  });
  it('respects working hours, the past and double booking', async () => {
    await book(FUTURE(10));
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(22)})`)).toMatch(/not working/);
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', now() - interval '1 day')`)).toMatch(/future/);
    await su(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, booked_start, booked_end) values ('${ID.fA}','${ID.custA2}','${ID.vendorA}',100, ${FUTURE(15)}, ${FUTURE(15)} + interval '1 hour')`);
    expect(await errorOf(db, ID.custA, `select public.reschedule_order('${ID.orderA}', ${FUTURE(15)})`)).toMatch(/already booked/);
  });
});

describe('shows-up guarantee', () => {
  it('waits for the grace time, then cancels, gives a strike and compensates the customer', async () => {
    await su(`insert into reward_rules (action, audience, coins) values ('vendor_no_show','customer',50) on conflict do nothing`);
    await book(`now() - interval '10 minutes'`);
    expect(await errorOf(db, ID.custA, `select public.report_no_show('${ID.orderA}')`)).toMatch(/wait a little longer/);
    await book(`now() - interval '2 hours'`);
    const before = await coins(ID.custA);
    expect(await errorOf(db, ID.vendorA, `select public.report_no_show('${ID.orderA}')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select public.report_no_show('${ID.orderA}')`)).toBeNull();
    expect(await one(`select status, cancel_reason from orders where id = '${ID.orderA}'`)).toEqual({ status: 'cancelled', cancel_reason: 'vendor_no_show' });
    expect(await as(db, ID.vendorA, `select kind from vendor_strikes`)).toEqual([{ kind: 'no_show' }]);
    expect(await coins(ID.custA)).toBe(before + 50);
    expect(await errorOf(db, ID.custA, `select public.report_no_show('${ID.orderA}')`)).toMatch(/cannot be reported/);
  });
  it('needs a booking and an accepted order', async () => {
    expect(await errorOf(db, ID.custA, `select public.report_no_show('${ID.orderA}')`)).toMatch(/cannot be reported/);
    await book(`now() - interval '2 hours'`);
    await setOrder(`status = 'started'`);
    expect(await errorOf(db, ID.custA, `select public.report_no_show('${ID.orderA}')`)).toMatch(/cannot be reported/);
  });
  it('a provider cancelling an accepted order gets a strike, a late one also compensates the customer', async () => {
    await book(`now() + interval '30 minutes'`);
    const before = await coins(ID.custA);
    await as(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${ID.orderA}'`);
    expect(await as(db, ID.vendorA, `select kind from vendor_strikes`)).toEqual([{ kind: 'late_cancel' }]);
    expect(await one(`select cancel_reason from orders where id = '${ID.orderA}'`)).toEqual({ cancel_reason: 'vendor' });
    expect(await coins(ID.custA)).toBe(before + 30);
  });
  it('an early cancel is a plain strike without compensation, and a request refusal or customer cancel is no strike', async () => {
    await book(FUTURE(10));
    const before = await coins(ID.custA);
    await as(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${ID.orderA}'`);
    expect(await as(db, ID.vendorA, `select kind from vendor_strikes`)).toEqual([{ kind: 'vendor_cancel' }]);
    expect(await coins(ID.custA)).toBe(before);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values ('00000000-0000-0000-0000-0000000000e9','${ID.fA}','${ID.custA2}','${ID.vendorA}',100)`);
    await as(db, ID.vendorA, `update orders set status = 'cancelled' where id = '00000000-0000-0000-0000-0000000000e9'`);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor, status) values ('00000000-0000-0000-0000-0000000000e8','${ID.fA}','${ID.custA2}','${ID.vendorA}',100,'accepted')`);
    await as(db, ID.custA2, `update orders set status = 'cancelled' where id = '00000000-0000-0000-0000-0000000000e8'`);
    expect(await as(db, ID.vendorA, `select kind from vendor_strikes`)).toHaveLength(1);
  });
  it('strikes are private to the provider and staff, and staff can void a wrong one', async () => {
    await book(`now() - interval '2 hours'`);
    await as(db, ID.custA, `select public.report_no_show('${ID.orderA}')`);
    expect(await as(db, ID.vendorA2, `select * from vendor_strikes`)).toHaveLength(0);
    expect(await as(db, ID.custA, `select * from vendor_strikes`)).toHaveLength(0);
    const id = (await as<{ id: string }>(db, ID.staffA, `select id from vendor_strikes`))[0]!.id;
    expect(await errorOf(db, ID.vendorA, `select public.void_strike('${id}')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.void_strike('${id}')`)).toBeNull();
    expect((await as<{ strike_count: number }>(db, ID.custA, `select strike_count from vendor_reliability where vendor_id = '${ID.vendorA}'`))[0]?.strike_count).toBe(0);
  });
});

describe('reliability score', () => {
  it('shows the share of finished jobs without strikes, only inside the viewer\'s area', async () => {
    await su(`update orders set status = 'cancelled' where id = '${ID.orderA}'`);
    expect((await as<{ score: number | null }>(db, ID.custA, `select score from vendor_reliability where vendor_id = '${ID.vendorA}'`))[0]?.score).toBeNull();
    await su(`insert into vendor_strikes (franchise_id, vendor_id, order_id, kind) values ('${ID.fA}','${ID.vendorA}','${ID.orderA}','no_show')`);
    expect((await as<{ score: number; strike_count: number }>(db, ID.custA, `select score, strike_count from vendor_reliability where vendor_id = '${ID.vendorA}'`))[0]).toEqual({ score: 0, strike_count: 1 });
    expect(await as(db, ID.custB, `select * from vendor_reliability where vendor_id = '${ID.vendorA}'`)).toHaveLength(0);
    expect((await as(db, ID.master, `select * from vendor_reliability where vendor_id = '${ID.vendorA}'`))).toHaveLength(1);
  });
});

describe('franchise rules', () => {
  it('only staff of that franchise or the master can change them, within range', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_order_rules('${ID.fA}', 60, 30, 120)`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.set_order_rules('${ID.fB}', 60, 30, 120)`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, `select public.set_order_rules('${ID.fA}', 60, 1, 120)`)).toMatch(/out of range/);
    expect(await errorOf(db, ID.staffA, `select public.set_order_rules('${ID.fA}', 60, 45, 90)`)).toBeNull();
    expect(await one(`select reschedule_window_minutes as r, no_show_grace_minutes as g, late_cancel_minutes as l from franchises where id = '${ID.fA}'`)).toEqual({ r: 60, g: 45, l: 90 });
  });
});
