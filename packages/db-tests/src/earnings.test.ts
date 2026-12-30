import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

type Totals = { jobs: number; amounts: { currency: string; amount_minor: number }[] };
type Earnings = { today: Totals; week: Totals; month: Totals; total: Totals; cancelled_month: number; visits_month: number; days: { day: string; jobs: number; amount_minor: number; visits: number }[]; best_sellers: { title: string; quantity: number; amount_minor: number }[] };

/** A finished job placed `daysAgo` days back. The price already has any coupon taken off. */
const job = async (price: number, extras: number, daysAgo: number, customer: string = ID.custA, status: 'done' | 'cancelled' = 'done'): Promise<string> => {
  const id = (await db.query<{ id: string }>(
    `insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, approved_extras_minor, status, proof_photo_count, created_at)
     values ('${ID.fA}','${customer}','${ID.vendorA}',${price},${extras},'${status}',1, now() - interval '${daysAgo} days') returning id`)).rows[0]?.id ?? '';
  return id;
};
const earnings = async (days = 30) => (await as<{ e: Earnings }>(db, ID.vendorA, `select public.my_earnings(${days}) as e`))[0]!.e;

describe('earnings', () => {
  it('adds finished jobs only, with approved extras, over today, 7 days, 30 days and all time', async () => {
    await job(1000, 200, 0);
    await job(500, 0, 3);
    await job(700, 0, 20);
    await job(900, 0, 60);
    await job(9999, 0, 0, ID.custA, 'cancelled');
    const e = await earnings();
    expect(e.today).toEqual({ jobs: 1, amounts: [{ currency: 'THB', amount_minor: 1200 }] });
    expect(e.week).toEqual({ jobs: 2, amounts: [{ currency: 'THB', amount_minor: 1700 }] });
    expect(e.month).toEqual({ jobs: 3, amounts: [{ currency: 'THB', amount_minor: 2400 }] });
    expect(e.total).toEqual({ jobs: 4, amounts: [{ currency: 'THB', amount_minor: 3300 }] });
    expect(e.cancelled_month).toBe(1);
  });
  it('gives one entry per day, oldest first, with zeros for quiet days', async () => {
    await job(1000, 0, 1);
    const e = await earnings(7);
    expect(e.days).toHaveLength(7);
    expect(e.days.map((d) => d.day)).toEqual([...e.days.map((d) => d.day)].sort());
    expect(e.days.filter((d) => d.jobs > 0)).toHaveLength(1);
    expect(e.days[5]).toMatchObject({ jobs: 1, amount_minor: 1000 });
    expect((await earnings(500)).days).toHaveLength(90);
    expect((await earnings(0)).days).toHaveLength(1);
  });
  it('ranks best sellers by quantity from finished jobs only', async () => {
    const a = await job(1000, 0, 1);
    const b = await job(1000, 0, 2);
    const c = await job(1000, 0, 2, ID.custA, 'cancelled');
    await db.exec(`insert into order_items (order_id, franchise_id, title, price_minor, quantity) values
      ('${a}','${ID.fA}','Tap repair',500,2), ('${b}','${ID.fA}','Tap repair',500,1), ('${b}','${ID.fA}','Pipe check',300,1), ('${c}','${ID.fA}','Cancelled thing',100,9)`);
    expect((await earnings()).best_sellers).toEqual([{ title: 'Tap repair', quantity: 3, amounts: [{ currency: 'THB', amount_minor: 1500 }] }, { title: 'Pipe check', quantity: 1, amounts: [{ currency: 'THB', amount_minor: 300 }] }]);
  });
  it('shows a provider only their own numbers and nobody else any', async () => {
    await job(1000, 0, 0);
    const other = (await as<{ e: Earnings }>(db, ID.vendorA2, `select public.my_earnings(7) as e`))[0]!.e;
    expect(other.total).toEqual({ jobs: 0, amounts: [] });
    expect(await errorOf(db, ID.custA, `select public.my_earnings(7)`)).toMatch(/only providers/);
    expect(await errorOf(db, 'anon', `select public.my_earnings(7)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select * from shop_visits`)).toMatch(/permission denied/);
  });
});

describe('shop visits', () => {
  it('counts a visit on an approved, published shop, not the shop\'s own, not unknown shops', async () => {
    await db.exec(`update vendors set published = true where id = '${ID.vendorA}'`);
    await as(db, 'anon', `select public.record_shop_visit('${ID.vendorA}')`);
    await as(db, ID.custA, `select public.record_shop_visit('${ID.vendorA}')`);
    await as(db, ID.vendorA, `select public.record_shop_visit('${ID.vendorA}')`);
    await as(db, 'anon', `select public.record_shop_visit('${ID.vendorB}')`);
    await as(db, 'anon', `select public.record_shop_visit('00000000-0000-0000-0000-00000000dead')`);
    expect((await earnings()).visits_month).toBe(2);
    const today = (await earnings(1)).days[0];
    expect(today?.visits).toBe(2);
    expect((await db.query(`select 1 from shop_visits where vendor_id = '${ID.vendorB}'`)).rows).toHaveLength(0);
  });
  it('is not counted for a shop that is not published', async () => {
    await db.exec(`update vendors set published = false where id = '${ID.vendorA}'`);
    await as(db, 'anon', `select public.record_shop_visit('${ID.vendorA}')`);
    expect((await earnings()).visits_month).toBe(0);
  });
});

describe('customers and rebook reminders', () => {
  const customers = async () => (await as<{ c: { customer_id: string; jobs: number; spent: unknown; can_remind: boolean; last_reminder_at: string | null }[] }>(db, ID.vendorA, `select public.my_customers() as c`))[0]!.c;
  const outbox = async (user: string) => (await db.query<{ title: string; title_th: string; data: Record<string, unknown> }>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, data from push_outbox where user_id = '${user}'`)).rows;

  it('lists people with a finished job, with their totals', async () => {
    await job(1000, 100, 5);
    await job(500, 0, 2);
    await job(300, 0, 1, ID.custA2, 'cancelled');
    const list = await customers();
    expect(list).toHaveLength(1);
    expect(list[0]).toMatchObject({ customer_id: ID.custA, jobs: 2, spent: [{ currency: 'THB', amount_minor: 1600 }], can_remind: true, last_reminder_at: null });
    expect(await errorOf(db, ID.custA, `select public.my_customers()`)).toMatch(/only providers/);
  });
  it('sends one reminder in Thai and English, once in 14 days', async () => {
    await db.exec(`insert into device_push_tokens (user_id, token, platform, app) values ('${ID.custA}', 'ExponentPushToken[cust]', 'ios', 'customer')`);
    await job(1000, 0, 5);
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA}')`)).toBeNull();
    const [m] = await outbox(ID.custA);
    expect(m?.title).toContain('would love to see you again');
    expect(m?.title_th).toContain('ยินดีให้บริการ');
    expect(m?.data).toMatchObject({ shopId: ID.vendorA, kind: 'promotions', messageKey: 'rebook.reminder' });
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA}')`)).toMatch(/recently/);
    expect(await outbox(ID.custA)).toHaveLength(1);
    expect((await customers())[0]).toMatchObject({ can_remind: false });
    await db.exec(`update rebook_reminders set sent_at = now() - interval '15 days'`);
    expect((await customers())[0]).toMatchObject({ can_remind: true });
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA}')`)).toBeNull();
    expect(await outbox(ID.custA)).toHaveLength(2);
  });
  it('is only an in-app notice, not a push, when the customer turned promotions off', async () => {
    await db.exec(`insert into device_push_tokens (user_id, token, platform, app) values ('${ID.custA}', 'ExponentPushToken[cust]', 'ios', 'customer')`);
    await db.exec(`insert into notification_prefs (user_id, promotions) values ('${ID.custA}', false)`);
    await job(1000, 0, 5);
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA}')`)).toBeNull();
    expect(await outbox(ID.custA)).toHaveLength(0);
    expect((await db.query(`select 1 from notifications where user_id = '${ID.custA}' and kind = 'promotions'`)).rows).toHaveLength(1);
  });
  it('refuses people who are not customers yet, blocked people, customers and guests', async () => {
    await job(1000, 0, 5);
    await job(100, 0, 5, ID.custA2, 'cancelled');
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA2}')`)).toMatch(/not your customer/);
    await db.exec(`insert into user_blocks (blocker_id, blocked_id) values ('${ID.custA}','${ID.vendorA}')`);
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA}')`)).toMatch(/cannot be reminded/);
    expect((await customers())[0]).toMatchObject({ can_remind: false });
    expect(await errorOf(db, ID.custA, `select public.send_rebook_reminder('${ID.custA2}')`)).toMatch(/only providers/);
    expect(await errorOf(db, 'anon', `select public.send_rebook_reminder('${ID.custA}')`)).not.toBeNull();
    expect(await outbox(ID.custA)).toHaveLength(0);
  });
  it('the reminder tables cannot be read or written directly', async () => {
    expect(await errorOf(db, ID.vendorA, `select * from rebook_reminders`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.vendorA, `insert into rebook_reminders (vendor_id, customer_id) values ('${ID.vendorA}','${ID.custA}')`)).toMatch(/permission denied/);
  });
});
