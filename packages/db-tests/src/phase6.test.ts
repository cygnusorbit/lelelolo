import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };

describe('master admin functions', () => {
  it('only the master can change roles, and only for customers, staff and affiliates', async () => {
    expect(await errorOf(db, ID.staffA, `select public.set_user_role('${ID.custA}', 'franchise', '${ID.fA}')`)).toContain('only the master');
    expect(await errorOf(db, ID.custA, `select public.set_user_role('${ID.custA}', 'franchise', '${ID.fA}')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_user_role('${ID.custA}', 'master', null)`)).toContain('cannot be set here');
    expect(await errorOf(db, ID.master, `select public.set_user_role('${ID.vendorA}', 'customer', null)`)).toContain('cannot be changed');
    expect(await errorOf(db, ID.master, `select public.set_user_role('${ID.custA}', 'franchise', null)`)).toContain('franchise not found');
    await as(db, ID.master, `select public.set_user_role('${ID.custA}', 'franchise', '${ID.fB}')`);
    expect(await as(db, ID.master, `select role, franchise_id from profiles where id = '${ID.custA}'`)).toEqual([{ role: 'franchise', franchise_id: ID.fB }]);
  });
  it('master manages franchises; staff and customers cannot', async () => {
    await as(db, ID.master, `insert into franchises (name) values ('Chiang Mai')`);
    expect(await errorOf(db, ID.staffA, `insert into franchises (name) values ('Nope')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `update franchises set name = 'x'`)).toBeNull(); // RLS hides the rows: nothing changes
    expect((await as<{ name: string }>(db, ID.master, 'select name from franchises order by name')).map((r) => r.name)).not.toContain('x');
  });
  it('franchise staff approve their own providers only; rejected shops stay hidden', async () => {
    await su(`alter table vendors disable trigger vendors_rules`);
    await su(`update vendors set approval_status = 'pending', approved = false where id in ('${ID.vendorA}','${ID.vendorB}')`);
    await su(`alter table vendors enable trigger vendors_rules`);
    await as(db, ID.staffA, `update vendors set approval_status = 'approved' where id = '${ID.vendorA}'`);
    await as(db, ID.staffA, `update vendors set approval_status = 'approved' where id = '${ID.vendorB}'`);
    const rows = await as<{ id: string; approved: boolean; approval_status: string }>(db, ID.master, 'select id, approved, approval_status from vendors where id in (\'' + ID.vendorA + '\',\'' + ID.vendorB + '\')');
    expect(rows.find((r) => r.id === ID.vendorA)).toMatchObject({ approved: true, approval_status: 'approved' });
    expect(rows.find((r) => r.id === ID.vendorB)).toMatchObject({ approved: false, approval_status: 'pending' });
    await as(db, ID.staffA, `update vendors set approval_status = 'rejected' where id = '${ID.vendorA}'`);
    expect(await as(db, 'anon', `select 1 from vendors where id = '${ID.vendorA}'`)).toHaveLength(0);
  });
  it('dashboard numbers: master sees all or one franchise, staff only their own', async () => {
    const all = await as<Record<string, string | number>>(db, ID.master, 'select * from public.franchise_stats(null)');
    expect(Number(all[0]?.vendors_total)).toBe(3);
    const a = await as<Record<string, string | number>>(db, ID.staffA, `select * from public.franchise_stats('${ID.fA}')`);
    expect(a[0]).toMatchObject({ vendors_total: 2, vendors_approved: 2, vendors_online: 1, customers: 2, orders_30d: 1, orders_done_30d: 0 });
    expect(await errorOf(db, ID.staffA, `select * from public.franchise_stats('${ID.fB}')`)).toContain('not allowed');
    expect(await errorOf(db, ID.staffA, 'select * from public.franchise_stats(null)')).toContain('not allowed');
    expect(await errorOf(db, ID.custA, `select * from public.franchise_stats('${ID.fA}')`)).toContain('not allowed');
  });
});

describe('rewards', () => {
  const setup = async (onceForCustomer = false) => {
    await su(`insert into reward_rules (action, audience, coins, once_per_user) values ('order_done', 'customer', 10, ${onceForCustomer}), ('order_done', 'vendor', 20, false)`);
  };
  const balance = async (who: string) => Number((await as<{ s: string }>(db, who, `select coalesce(sum(amount),0) as s from token_ledger where user_id = '${who}' and reason like 'reward:%'`))[0]?.s);
  const done = async (id: string) => { await su(`update orders set status = 'accepted' where id = '${id}'`); await su(`update orders set status = 'started' where id = '${id}'`); await su(`alter table orders disable trigger orders_proof_guard`); await su(`update orders set proof_photo_count = 1 where id = '${id}'`); await su(`alter table orders enable trigger orders_proof_guard`); await su(`update orders set status = 'done' where id = '${id}'`); };

  it('gives coins to the customer and the provider when an order is done, using the master rules', async () => {
    await setup();
    await done(ID.orderA);
    expect(await balance(ID.custA)).toBe(10);
    expect(await balance(ID.vendorA)).toBe(20);
  });
  it('gives nothing when the rule is inactive or the coin type is missing', async () => {
    await su(`update token_types set earnable = false`);
    await setup();
    await done(ID.orderA);
    expect(await balance(ID.custA)).toBe(0);
  });
  it('honours once-per-user', async () => {
    await setup(true);
    await done(ID.orderA);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values ('00000000-0000-0000-0000-0000000000e9','${ID.fA}','${ID.custA}','${ID.vendorA}',1000)`);
    await done('00000000-0000-0000-0000-0000000000e9');
    expect(await balance(ID.custA)).toBe(10); // second order: no more coins
  });
  it('honours the daily cap (awards per day)', async () => {
    await su(`insert into reward_rules (action, audience, coins, daily_cap) values ('order_done', 'customer', 10, 1)`);
    await done(ID.orderA);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values ('00000000-0000-0000-0000-0000000000e9','${ID.fA}','${ID.custA}','${ID.vendorA}',1000)`);
    await done('00000000-0000-0000-0000-0000000000e9');
    expect(await balance(ID.custA)).toBe(10);
  });
  it('people cannot write to the ledger or the rules themselves', async () => {
    expect(await errorOf(db, ID.custA, `insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values ('${ID.custA}','${ID.tokenType}',999,0,'x')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into reward_rules (action, audience, coins) values ('x','customer',5)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into reward_rules (action, audience, coins) values ('order_done','customer',5), ('order_done','customer',6)`)).not.toBeNull(); // one active rule per action and audience
  });
});

describe('affiliates, referrals and commissions', () => {
  const apply = async (who: string) => (await as<{ c: string }>(db, who, 'select public.apply_affiliate() as c'))[0]?.c ?? '';
  const approve = async (who: string, bps = 1000) => as(db, ID.master, `select public.approve_affiliate('${who}', ${bps})`);
  // Provider A2 is the new provider who signs up with custA's code (A2 is not approved yet in these tests).
  const unapprove = () => su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);

  it('anyone in a franchise can apply; the code is stable; the master cannot', async () => {
    const c = await apply(ID.custA);
    expect(c).toMatch(/^[A-Z0-9]{8}$/);
    expect(await apply(ID.custA)).toBe(c);
    expect(await errorOf(db, ID.master, 'select public.apply_affiliate()')).toContain('franchise');
    expect(await errorOf(db, 'anon', 'select public.apply_affiliate()')).not.toBeNull();
    expect(await errorOf(db, ID.custA2, `select public.approve_affiliate('${ID.custA}', 500)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.approve_affiliate('${ID.custA}', 5000)`)).toContain('between');
  });
  it('a code works only after approval, only for a not-yet-approved provider, once, in the same franchise', async () => {
    await unapprove();
    const c = await apply(ID.custA);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${c}')`)).toContain('code not found'); // not approved yet
    await approve(ID.custA);
    expect(await errorOf(db, ID.vendorB, `select public.use_referral_code('${c}')`)).toContain('code not found'); // other franchise
    expect(await errorOf(db, ID.custA2, `select public.use_referral_code('${c}')`)).toContain('only providers');
    expect(await errorOf(db, ID.vendorA, `select public.use_referral_code('${c}')`)).toContain('before your shop is approved');
    await as(db, ID.vendorA2, `select public.use_referral_code('${c.toLowerCase()}')`);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${c}')`)).toContain('already used');
    expect(await as(db, ID.custA, 'select 1 from referrals')).toHaveLength(1);
    expect(await as(db, ID.vendorA2, 'select 1 from referrals')).toHaveLength(0); // the referred provider does not see the list
  });
  it('an affiliate cannot refer themselves', async () => {
    await unapprove();
    const c = await apply(ID.vendorA2);
    await approve(ID.vendorA2);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${c}')`)).toContain('own code');
  });
  it('commission = payment x rate, once per payment, pending then approved then paid, master only', async () => {
    await unapprove();
    const c = await apply(ID.custA);
    await approve(ID.custA, 1000);
    await as(db, ID.vendorA2, `select public.use_referral_code('${c}')`);
    expect(await errorOf(db, ID.custA, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.record_commission('${ID.vendorA2}', 0, 'inv-1')`)).toContain('invalid');
    expect(await errorOf(db, ID.master, `select public.record_commission('${ID.vendorA2}', 100, ' ')`)).toContain('reference');
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`);
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`); // same payment again: ignored
    expect(await as(db, ID.master, `select public.record_commission('${ID.vendorA}', 29900, 'inv-2') as id`)).toEqual([{ id: null }]); // nobody referred this provider
    expect(await as(db, ID.custA, 'select amount_minor, status from affiliate_commissions')).toEqual([{ amount_minor: 2990, status: 'pending' }]);
    expect(await as(db, ID.staffA, 'select 1 from affiliate_commissions')).toHaveLength(1);
    expect(await as(db, ID.custB, 'select 1 from affiliate_commissions')).toHaveLength(0);
    expect(await errorOf(db, ID.custA, 'update affiliate_commissions set amount_minor = 99999')).not.toBeNull();
    // Paying goes through a monthly payout batch (0021): a pending commission is not in a payout yet.
    expect(await as(db, ID.master, `select public.create_affiliate_payouts('2026-12') as n`)).toEqual([{ n: 0 }]);
    expect(await errorOf(db, ID.custA, `select public.approve_commissions('${ID.custA}')`)).toContain('only the master');
    expect(await as(db, ID.master, `select public.approve_commissions('${ID.custA}') as p`)).toEqual([{ p: 2990 }]);
    expect(await as(db, ID.master, `select public.create_affiliate_payouts('2026-12') as n`)).toEqual([{ n: 1 }]);
    const [{ id: payout } = { id: '' }] = await as<{ id: string }>(db, ID.master, 'select id from affiliate_payouts');
    await as(db, ID.master, `select public.mark_affiliate_payout_paid('${payout}', 'transfer-1')`);
    expect(await as(db, ID.master, 'select status from affiliate_commissions')).toEqual([{ status: 'paid' }]);
    const [{ id } = { id: '' }] = await as<{ id: string }>(db, ID.master, 'select id from affiliate_commissions');
    expect(await errorOf(db, ID.master, `select public.void_commission('${id}')`)).toContain('already paid');
  });
  it('a rate of zero accrues nothing', async () => {
    await unapprove();
    const c = await apply(ID.custA);
    await approve(ID.custA, 0);
    await as(db, ID.vendorA2, `select public.use_referral_code('${c}')`);
    expect(await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1') as id`)).toEqual([{ id: null }]);
  });
});
