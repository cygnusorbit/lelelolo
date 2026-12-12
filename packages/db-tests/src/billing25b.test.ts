import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const run = async (sql: string) => { await su('reset role'); return (await db.query<{ r: Record<string, unknown> }>(sql)).rows[0]!.r; };
const T0 = '2026-12-01T00:00:00Z';
const prices = (std: string | number = 49900, stdId = `'price_std'`, wl: string | number = 149900, wlId = `'price_wl'`) =>
  `select public.set_franchise_prices(${std}, ${stdId}, ${wl}, ${wlId})`;
const fsub = (event: string, over: { at?: string; sub?: string; customer?: string; franchise?: string | null; status?: string; cancel?: boolean } = {}) => {
  const f = over.franchise === undefined ? `'${ID.fA}'` : over.franchise === null ? 'null' : `'${over.franchise}'`;
  return `select public.billing_apply_franchise_subscription('${event}', '${over.at ?? T0}', '${over.sub ?? 'fsub_1'}', '${over.customer ?? 'cus_f1'}', ${f}, '${over.status ?? 'active'}', now() + interval '30 days', ${over.cancel ?? false}) as r`;
};
const invoice = (event: string, id: string, amount = 29900, paid = true, customer = 'cus_1', pi: string | null = null) =>
  `select public.billing_apply_invoice('${event}', '${id}', '${customer}', ${amount}, 'thb', ${paid}, ${pi === null ? 'null' : `'${pi}'`}) as r`;
const vsub = `select public.billing_apply_subscription('evt_v', '${T0}', 'sub_1', 'cus_1', '${ID.vendorA}', 'active', now() + interval '30 days', false) as r`;
const myF = async (id: string) => (await as<{ m: Record<string, unknown> }>(db, id, 'select public.my_franchise_billing() as m'))[0]!.m;
const report = async () => (await as<{ r: Record<string, unknown> }>(db, ID.master, 'select public.get_billing_report() as r'))[0]!.r;
const count = async (sql: string) => Number((await db.query<{ n: string }>(sql)).rows[0]!.n);

beforeEach(async () => { db = await makeDb(); });

describe('franchise prices and plan', () => {
  it('only the Master sets prices, and the values are checked', async () => {
    expect(await errorOf(db, ID.staffA, prices())).toContain('only the Master');
    expect(await errorOf(db, ID.master, prices(0))).toContain('more than zero');
    expect(await errorOf(db, ID.master, prices(100, `'nope'`))).toContain('looks wrong');
    expect(await errorOf(db, ID.master, prices())).toBeNull();
    const s = (await as<{ s: Record<string, unknown> }>(db, ID.master, 'select public.get_billing_settings() as s'))[0]!.s;
    expect(s).toMatchObject({ std_price_minor: 49900, std_price_id: 'price_std', wl_price_minor: 149900, wl_price_id: 'price_wl', franchise_subscribers: 0 });
  });
  it('franchise staff see their plan; nobody else does', async () => {
    expect(await errorOf(db, ID.vendorA, 'select public.my_franchise_billing()')).toContain('only franchise staff');
    expect(await errorOf(db, ID.master, 'select public.my_franchise_billing()')).toContain('only franchise staff');
    expect(await myF(ID.staffA)).toMatchObject({ plan: 'standard', can_buy: false, has_subscription: false, price_minor: null });
    await as(db, ID.master, prices()); await su(`update pro_settings set everyone_pro = false`); await as(db, ID.master, `select public.set_billing_settings(true, 29900, 'THB', 'price_pro', null)`);
    expect(await myF(ID.staffA)).toMatchObject({ can_buy: true, price_minor: 49900 });
    await su(`update franchises set plan = 'white_label' where id = '${ID.fA}'`);
    expect(await myF(ID.staffA)).toMatchObject({ plan: 'white_label', price_minor: 149900 });
  });
});

describe('server-only functions', () => {
  it('the apps cannot call the new ones', async () => {
    for (const who of [ID.vendorA, ID.staffA, ID.master, 'anon']) {
      expect(await errorOf(db, who, fsub('evt_x'))).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_franchise_checkout_info('${ID.staffA}')`)).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_set_franchise_customer('${ID.fA}', 'cus_x')`)).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_refund_info('${ID.master}', 'in_1')`)).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_apply_refund('e', 'in_1', null, 1)`)).toMatch(/permission denied/);
    }
    for (const t of ['billing_franchise_customers', 'billing_franchise_subscriptions', 'billing_failures']) {
      expect(await errorOf(db, ID.vendorA, `select * from ${t}`)).toMatch(/permission denied/);
    }
  });
  it('checkout info finds the staff member\'s franchise and its price', async () => {
    await as(db, ID.master, prices()); await su(`update pro_settings set everyone_pro = false`); await as(db, ID.master, `select public.set_billing_settings(true, 29900, 'THB', 'price_pro', null)`);
    const i = (await db.query<{ i: Record<string, unknown> }>(`select public.billing_franchise_checkout_info('${ID.staffA}') as i`)).rows[0]!.i;
    expect(i).toMatchObject({ franchise_id: ID.fA, can_buy: true, price_id: 'price_std', customer_id: null, has_subscription: false });
    expect((await db.query(`select public.billing_franchise_checkout_info('${ID.vendorA}') as i`)).rows[0]).toEqual({ i: null });
  });
});

describe('franchise subscriptions', () => {
  it('records paid-until, tells the staff once, and never changes the plan', async () => {
    expect(await run(fsub('evt_1'))).toMatchObject({ applied: true, franchise: ID.fA });
    expect(await run(fsub('evt_1'))).toMatchObject({ applied: false, reason: 'already handled' });
    await run(fsub('evt_2', { at: '2026-12-02T00:00:00Z' }));
    expect(await count(`select count(*) n from notifications where user_id = '${ID.staffA}' and title = 'Your franchise plan is on'`)).toBe(1);
    expect(await myF(ID.staffA)).toMatchObject({ has_subscription: true, status: 'active', plan: 'standard' });
    expect((await myF(ID.staffA))['paid_until']).not.toBeNull();
  });
  it('ignores older events, unknown franchises, and keeps cancel at period end', async () => {
    await run(fsub('evt_1', { at: '2026-12-05T00:00:00Z', cancel: true }));
    expect(await run(fsub('evt_2', { at: '2026-12-01T00:00:00Z', status: 'canceled' }))).toMatchObject({ applied: false, reason: 'older than the saved state' });
    expect(await myF(ID.staffA)).toMatchObject({ has_subscription: true, cancel_at_period_end: true });
    expect(await run(fsub('evt_3', { franchise: null, customer: 'cus_nobody', sub: 'fsub_9' }))).toMatchObject({ applied: false, reason: 'unknown franchise' });
  });
});

describe('invoices, failures and refunds', () => {
  it('a franchise invoice is recorded against the franchise', async () => {
    await run(fsub('evt_1'));
    expect(await run(invoice('evt_i1', 'in_f1', 49900, true, 'cus_f1', 'pi_f1'))).toMatchObject({ applied: true, franchise: ID.fA });
    expect((await db.query('select vendor_id, franchise_id, payment_intent from billing_invoices')).rows).toEqual([{ vendor_id: null, franchise_id: ID.fA, payment_intent: 'pi_f1' }]);
  });
  it('failed payments are counted per invoice, warn the right people, and close when paid', async () => {
    await run(vsub); await run(fsub('evt_1'));
    await run(invoice('evt_a', 'in_1', 29900, false));
    await run(invoice('evt_b', 'in_1', 29900, false));
    await run(invoice('evt_c', 'in_f', 49900, false, 'cus_f1'));
    expect((await db.query('select stripe_invoice_id, attempts from billing_failures order by 1')).rows).toEqual([{ stripe_invoice_id: 'in_1', attempts: 2 }, { stripe_invoice_id: 'in_f', attempts: 1 }]);
    expect(await count(`select count(*) n from notifications where user_id = '${ID.staffA}' and title = 'Your franchise plan payment did not go through'`)).toBe(1);
    expect(((await report())['failures'] as unknown[]).length).toBe(2);
    await run(invoice('evt_d', 'in_1', 29900, true));
    expect(((await report())['failures'] as { invoice: string }[]).map((f) => f.invoice)).toEqual(['in_f']);
  });
  it('a full refund voids the commission; a partial one does not; repeats change nothing', async () => {
    await su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);
    const code = (await as<{ c: string }>(db, ID.custA, 'select public.apply_affiliate() as c'))[0]!.c;
    await as(db, ID.master, `select public.approve_affiliate('${ID.custA}', 1000)`);
    await as(db, ID.vendorA2, `select public.use_referral_code('${code}')`);
    await run(`select public.billing_apply_subscription('evt_v', '${T0}', 'sub_2', 'cus_2', '${ID.vendorA2}', 'active', now() + interval '30 days', false) as r`);
    await run(invoice('evt_i', 'in_1', 29900, true, 'cus_2', 'pi_1'));
    expect(await count(`select count(*) n from affiliate_commissions where status = 'pending'`)).toBe(1);
    expect(await run(`select public.billing_apply_refund('evt_r1', 'in_1', null, 10000, '${ID.master}') as r`)).toMatchObject({ applied: true, refunded_minor: 10000, commissions_voided: 0 });
    expect(await count(`select count(*) n from affiliate_commissions where status = 'pending'`)).toBe(1);
    expect(await run(`select public.billing_apply_refund('evt_r2', null, 'pi_1', 29900) as r`)).toMatchObject({ applied: true, refunded_minor: 29900, commissions_voided: 1 });
    expect(await run(`select public.billing_apply_refund('evt_r2', null, 'pi_1', 29900) as r`)).toMatchObject({ applied: false, reason: 'already handled' });
    expect(await run(`select public.billing_apply_refund('evt_r3', 'in_1', null, 10000) as r`)).toMatchObject({ refunded_minor: 29900 }); // never goes down
    expect(await count(`select count(*) n from affiliate_commissions where status = 'void'`)).toBe(1);
  });
  it('a refund cannot be more than the payment, and an unknown invoice is ignored', async () => {
    await run(vsub); await run(invoice('evt_i', 'in_1', 29900, true, 'cus_1', 'pi_1'));
    await su('reset role');
    await expect(db.query(`select public.billing_apply_refund('evt_x', 'in_1', null, 30000)`)).rejects.toThrow(/more than the payment/);
    expect(await run(`select public.billing_apply_refund('evt_y', 'in_nope', null, 1) as r`)).toMatchObject({ applied: false, reason: 'unknown invoice' });
  });
  it('refund info is only given for the Master', async () => {
    await run(vsub); await run(invoice('evt_i', 'in_1', 29900, true, 'cus_1', 'pi_1'));
    expect(await run(`select public.billing_refund_info('${ID.master}', 'in_1') as r`)).toMatchObject({ is_master: true, found: true, payment_intent: 'pi_1', amount_minor: 29900, refunded_minor: 0, currency: 'thb' });
    expect(await run(`select public.billing_refund_info('${ID.vendorA}', 'in_1') as r`)).toEqual({ is_master: false });
    expect(await run(`select public.billing_refund_info('${ID.master}', 'in_nope') as r`)).toMatchObject({ is_master: true, found: false });
  });
});

describe('billing report', () => {
  it('is for the Master only', async () => {
    expect(await errorOf(db, ID.staffA, 'select public.get_billing_report()')).toContain('only the Master');
    expect(await errorOf(db, ID.vendorA, 'select public.get_billing_report()')).toContain('only the Master');
  });
  it('adds up recurring revenue, cash after refunds, and Pro by source', async () => {
    await as(db, ID.master, prices()); await su(`update pro_settings set everyone_pro = false`); await as(db, ID.master, `select public.set_billing_settings(true, 29900, 'THB', 'price_pro', null)`);
    await run(vsub); await run(fsub('evt_1'));
    await run(invoice('evt_i1', 'in_1', 29900, true, 'cus_1', 'pi_1'));
    await run(invoice('evt_i2', 'in_f', 49900, true, 'cus_f1', 'pi_2'));
    await run(`select public.billing_apply_refund('evt_r', 'in_1', null, 9900) as r`);
    await su(`update vendors set pro_until = now() + interval '5 days' where id = '${ID.vendorA2}'`);
    expect(await report()).toMatchObject({ currency: 'THB', mrr_minor: 29900 + 49900, provider_subscribers: 1, standard_franchises: 1, white_label_franchises: 0,
      cancelling: 0, pro_by_hand: 1, revenue_30d_minor: 29900 + 49900 - 9900, refunded_30d_minor: 9900 });
    const inv = (await report())['invoices'] as { invoice: string; who: string; refunded_minor: number }[];
    expect(inv.map((i) => i.invoice).sort()).toEqual(['in_1', 'in_f']);
    expect(inv.find((i) => i.invoice === 'in_1')).toMatchObject({ refunded_minor: 9900 });
  });
  it('leaves out subscriptions that are set to cancel', async () => {
    await as(db, ID.master, prices());
    await run(fsub('evt_1', { cancel: true }));
    expect(await report()).toMatchObject({ mrr_minor: 0, cancelling: 1 });
  });
});
