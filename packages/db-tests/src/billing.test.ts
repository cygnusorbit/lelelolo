import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const master = (sql: string) => as<Record<string, unknown>>(db, ID.master, sql);
const settings = (on: boolean, price: string | number = 29900, cur = `'THB'`, priceId = `'price_test1'`, plan = 'null') =>
  `select public.set_billing_settings(${on}, ${price}, ${cur}, ${priceId}, ${plan})`;
const T0 = '2026-12-01T00:00:00Z';
const sub = (event: string, over: { at?: string; sub?: string; customer?: string; vendor?: string | null; status?: string; end?: string | null; cancel?: boolean } = {}) => {
  const v = over.vendor === undefined ? `'${ID.vendorA}'` : over.vendor === null ? 'null' : `'${over.vendor}'`;
  const end = over.end === undefined ? `now() + interval '30 days'` : over.end === null ? 'null' : `'${over.end}'`;
  return `select public.billing_apply_subscription('${event}', '${over.at ?? T0}', '${over.sub ?? 'sub_1'}', '${over.customer ?? 'cus_1'}', ${v}, '${over.status ?? 'active'}', ${end}, ${over.cancel ?? false}) as r`;
};
const invoice = (event: string, id: string, amount = 29900, paid = true, customer = 'cus_1') =>
  `select public.billing_apply_invoice('${event}', '${id}', '${customer}', ${amount}, 'thb', ${paid}) as r`;
const proUntil = async (id: string) => (await db.query<{ p: string | null }>(`select pro_until as p from vendors where id = '${id}'`)).rows[0]!.p;
const notes = async (id: string, title: string) => Number((await db.query<{ n: string }>(`select count(*) n from notifications where user_id = '${id}' and title = '${title}'`)).rows[0]!.n);
const mine = async (id: string) => (await as<{ m: Record<string, unknown> }>(db, id, 'select public.my_billing() as m'))[0]!.m;
const run = async (sql: string) => { await su(`reset role`); return (await db.query<{ r: Record<string, unknown> }>(sql)).rows[0]!.r; };

beforeEach(async () => { db = await makeDb(); });

describe('billing settings', () => {
  it('only the Master sees and changes them, and the tables are closed', async () => {
    expect(await errorOf(db, ID.vendorA, 'select public.get_billing_settings()')).toContain('only the Master');
    expect(await errorOf(db, ID.staffA, settings(false))).toContain('only the Master');
    expect(await errorOf(db, ID.vendorA, 'select * from billing_settings')).toMatch(/permission denied/);
    expect(await errorOf(db, 'anon', 'select * from billing_subscriptions')).toMatch(/permission denied/);
    expect(await errorOf(db, ID.vendorA, 'select * from billing_invoices')).toMatch(/permission denied/);
  });
  it('starts switched off', async () => {
    const s = (await as<{ s: Record<string, unknown> }>(db, ID.master, 'select public.get_billing_settings() as s'))[0]!.s;
    expect(s).toMatchObject({ billing_on: false, pro_price_minor: null, currency: 'THB', everyone_pro: true, active_subscribers: 0 });
    expect(await mine(ID.vendorA)).toMatchObject({ can_buy: false, pro: true, everyone_pro: true, has_subscription: false });
  });
  it('checks the values', async () => {
    expect(await errorOf(db, ID.master, settings(false, 0))).toContain('more than zero');
    expect(await errorOf(db, ID.master, settings(false, 100, `'baht'`))).toContain('three capital letters');
    expect(await errorOf(db, ID.master, settings(false, 100, `'THB'`, `'prod_x'`))).toContain('looks wrong');
    expect(await errorOf(db, ID.master, settings(false, 100, `'THB'`, `'price_ok'`, `'${ID.cat}'`))).toContain('fee plan not found');
    expect(await errorOf(db, ID.master, settings(true, 'null', `'THB'`, 'null'))).toContain('needs a price');
  });
  it('cannot be switched on while everyone has Pro; then offers Pro to providers who are not Pro', async () => {
    expect(await errorOf(db, ID.master, settings(true))).toContain('Everyone has Pro');
    await master(`select public.set_pro_settings(false, 0, array['#1494b8'])`);
    expect(await errorOf(db, ID.master, settings(true))).toBeNull();
    expect(await mine(ID.vendorA)).toMatchObject({ can_buy: true, pro: false, price_minor: 29900, currency: 'THB' });
  });
  it('saves the fee plan used for affiliate commission', async () => {
    const plan = (await db.query<{ id: string }>(`insert into fee_plans (name, model, amount_minor) values ('Pro', 'subscription', 29900) returning id`)).rows[0]!.id;
    await master(settings(false, 29900, `'THB'`, `'price_test1'`, `'${plan}'`));
    expect((await db.query('select fee_plan_id from billing_settings')).rows).toEqual([{ fee_plan_id: plan }]);
  });
  it('only providers have a plan screen', async () => {
    expect(await errorOf(db, ID.custA, 'select public.my_billing()')).toContain('only providers');
  });
});

describe('server-only functions', () => {
  it('the apps cannot call them', async () => {
    for (const who of [ID.vendorA, ID.master, 'anon']) {
      expect(await errorOf(db, who, sub('evt_x'))).toMatch(/permission denied/);
      expect(await errorOf(db, who, invoice('evt_y', 'in_x'))).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_checkout_info('${ID.vendorA}')`)).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_set_customer('${ID.vendorA}', 'cus_x')`)).toMatch(/permission denied/);
    }
  });
  it('checkout info says whether to offer, the price, and what is already known about the person', async () => {
    await su(`select public.billing_set_customer('${ID.vendorA}', 'cus_1')`);
    let info = (await db.query<{ i: Record<string, unknown> }>(`select public.billing_checkout_info('${ID.vendorA}') as i`)).rows[0]!.i;
    expect(info).toMatchObject({ can_buy: false, customer_id: 'cus_1', has_subscription: false });
    await su(`update pro_settings set everyone_pro = false`);
    await master(settings(true));
    info = (await db.query<{ i: Record<string, unknown> }>(`select public.billing_checkout_info('${ID.vendorA}') as i`)).rows[0]!.i;
    expect(info).toMatchObject({ can_buy: true, price_id: 'price_test1' });
    expect((await db.query(`select public.billing_checkout_info('${ID.custA}') as i`)).rows[0]).toEqual({ i: null });
  });
  it('rejects a customer id that is not a Stripe id', async () => {
    await expect(db.exec(`select public.billing_set_customer('${ID.vendorA}', 'bad')`)).rejects.toThrow(/invalid customer id/);
  });
});

describe('subscription events', () => {
  it('a paid subscription gives Pro until the end of the period, and says so once', async () => {
    await su(`update pro_settings set everyone_pro = false; update vendors set pro_until = null`);
    expect(await mine(ID.vendorA)).toMatchObject({ pro: false });
    expect(await run(sub('evt_1'))).toMatchObject({ applied: true, vendor: ID.vendorA });
    expect(await proUntil(ID.vendorA)).not.toBeNull();
    expect(await mine(ID.vendorA)).toMatchObject({ pro: true, has_subscription: true, status: 'active', cancel_at_period_end: false });
    expect(await notes(ID.vendorA, 'Pro is on')).toBe(1);
    await run(sub('evt_2', { at: '2026-12-02T00:00:00Z' })); // a renewal: no second message
    expect(await notes(ID.vendorA, 'Pro is on')).toBe(1);
  });
  it('the same event twice changes nothing the second time', async () => {
    await run(sub('evt_1'));
    expect(await run(sub('evt_1'))).toMatchObject({ applied: false, reason: 'already handled' });
    expect((await db.query('select count(*)::int n from billing_subscriptions')).rows).toEqual([{ n: 1 }]);
  });
  it('never shortens a later date set by hand', async () => {
    await su(`update vendors set pro_until = now() + interval '400 days'`);
    const before = await proUntil(ID.vendorA);
    await run(sub('evt_1'));
    expect(await proUntil(ID.vendorA)).toEqual(before);
  });
  it('a cancelled subscription keeps the days already paid and gives no more', async () => {
    await su(`update vendors set pro_until = null`);
    await run(sub('evt_1', { end: '2026-12-31T00:00:00Z' }));
    await run(sub('evt_2', { at: '2026-12-05T00:00:00Z', status: 'canceled', end: '2027-02-01T00:00:00Z' }));
    expect(new Date((await proUntil(ID.vendorA))!).toISOString()).toBe('2026-12-31T00:00:00.000Z');
    expect(await mine(ID.vendorA)).toMatchObject({ has_subscription: false, status: 'canceled' });
  });
  it('shows that a cancellation is coming', async () => {
    await run(sub('evt_1', { cancel: true }));
    expect(await mine(ID.vendorA)).toMatchObject({ has_subscription: true, cancel_at_period_end: true });
  });
  it('an older event never overwrites a newer one', async () => {
    await run(sub('evt_new', { at: '2026-12-10T00:00:00Z', status: 'past_due' }));
    expect(await run(sub('evt_old', { at: '2026-12-02T00:00:00Z', status: 'active' }))).toMatchObject({ applied: false });
    expect((await db.query('select status from billing_subscriptions')).rows).toEqual([{ status: 'past_due' }]);
  });
  it('finds the provider from the Stripe customer, and ignores an unknown one', async () => {
    await su(`select public.billing_set_customer('${ID.vendorA}', 'cus_known')`);
    expect(await run(sub('evt_1', { vendor: null, customer: 'cus_known' }))).toMatchObject({ applied: true, vendor: ID.vendorA });
    expect(await run(sub('evt_2', { vendor: null, customer: 'cus_unknown', sub: 'sub_2' }))).toMatchObject({ applied: false, reason: 'unknown provider' });
  });
  it('refuses a paid period that is absurdly far away', async () => {
    await expect(db.exec(sub('evt_1', { end: '2090-01-01T00:00:00Z' }))).rejects.toThrow(/too far/);
  });
  it('counts active subscribers for the Master', async () => {
    await run(sub('evt_1'));
    const s = (await as<{ s: { active_subscribers: number } }>(db, ID.master, 'select public.get_billing_settings() as s'))[0]!.s;
    expect(s.active_subscribers).toBe(1);
  });
});

describe('invoice events', () => {
  it('records a paid invoice once and sends no commission to a provider nobody referred', async () => {
    await run(sub('evt_1'));
    expect(await run(invoice('evt_i1', 'in_1'))).toMatchObject({ applied: true });
    await run(invoice('evt_i1b', 'in_1')); // Stripe may send a second event for the same invoice
    expect((await db.query('select stripe_invoice_id, amount_minor, currency from billing_invoices')).rows).toEqual([{ stripe_invoice_id: 'in_1', amount_minor: 29900, currency: 'THB' }]);
    expect((await db.query('select count(*)::int n from affiliate_commissions')).rows).toEqual([{ n: 0 }]);
  });
  it('a referred provider earns the affiliate a commission once per invoice, using the billing fee plan rate', async () => {
    await su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);
    const code = (await as<{ c: string }>(db, ID.custA, 'select public.apply_affiliate() as c'))[0]!.c;
    await as(db, ID.master, `select public.approve_affiliate('${ID.custA}', 1000)`);
    await as(db, ID.vendorA2, `select public.use_referral_code('${code}')`);
    const plan = (await db.query<{ id: string }>(`insert into fee_plans (name, model, amount_minor) values ('Pro', 'subscription', 29900) returning id`)).rows[0]!.id;
    await as(db, ID.master, `insert into affiliate_plan_rates (fee_plan_id, commission_bps, months) values ('${plan}', 2000, 12)`);
    await as(db, ID.master, settings(false, 29900, `'THB'`, `'price_test1'`, `'${plan}'`));
    await run(sub('evt_1', { vendor: ID.vendorA2, customer: 'cus_2', sub: 'sub_2' }));
    await run(invoice('evt_i1', 'in_1', 29900, true, 'cus_2'));
    await run(invoice('evt_i2', 'in_1', 29900, true, 'cus_2'));
    expect((await db.query('select source, amount_minor, rate_bps from affiliate_commissions')).rows).toEqual([{ source: 'stripe:in_1', amount_minor: 5980, rate_bps: 2000 }]);
  });
  it('a failed payment warns the provider and leaves the paid days alone', async () => {
    await su(`update vendors set pro_until = null`);
    await run(sub('evt_1', { end: '2026-12-31T00:00:00Z' }));
    await run(invoice('evt_f1', 'in_2', 29900, false));
    expect(await notes(ID.vendorA, 'Your Pro payment did not go through')).toBe(1);
    expect(new Date((await proUntil(ID.vendorA))!).toISOString()).toBe('2026-12-31T00:00:00.000Z');
    expect((await db.query('select count(*)::int n from billing_invoices')).rows).toEqual([{ n: 0 }]);
  });
  it('ignores an invoice for an unknown customer', async () => {
    expect(await run(invoice('evt_i9', 'in_9', 29900, true, 'cus_nobody'))).toMatchObject({ applied: false, reason: 'unknown provider' });
  });
});
