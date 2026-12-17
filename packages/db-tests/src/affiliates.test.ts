import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const apply = async (who: string) => (await as<{ c: string }>(db, who, 'select public.apply_affiliate() as c'))[0]?.c ?? '';
const approve = (who: string, bps = 1000) => as(db, ID.master, `select public.approve_affiliate('${who}', ${bps})`);
const unapprove = () => su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);
const settings = (window = 14, wh = 0, min = 0, link = 'null', flag = 10) => `select public.set_affiliate_settings(${window}, ${wh}, ${min}, ${link}, ${flag})`;
type Mine = { status: string; code?: string; link?: string | null; providers?: number; franchises?: number; pending_minor?: number; approved_minor?: number; paid_minor?: number; has_payout_details?: boolean; payouts?: { period: string; net_minor: number; status: string }[] };
const mine = async (who: string) => (await as<{ m: Mine }>(db, who, 'select public.my_affiliate() as m'))[0]!.m;
const plan = async (name: string): Promise<string> => (await db.query<{ id: string }>(`insert into fee_plans (name, model, amount_minor) values ('${name}', 'subscription', 29900) returning id`)).rows[0]?.id ?? '';
/** custA is an approved affiliate (10%) and provider A2 signed up with the code. */
const referred = async () => {
  await unapprove();
  const c = await apply(ID.custA);
  await approve(ID.custA, 1000);
  await as(db, ID.vendorA2, `select public.use_referral_code('${c}')`);
  return c;
};

beforeEach(async () => { db = await makeDb(); });

describe('affiliate settings and plan rates', () => {
  it('only the Master changes settings; values are checked; the share link is tidied', async () => {
    expect(await errorOf(db, ID.staffA, settings())).toContain('only the master');
    expect(await errorOf(db, ID.custA, settings())).toContain('only the master');
    expect(await errorOf(db, ID.master, settings(120))).not.toBeNull();
    expect(await errorOf(db, ID.master, settings(14, 5000))).not.toBeNull();
    expect(await errorOf(db, ID.master, settings(14, 300, 50000, "'http://insecure.example'"))).not.toBeNull();
    expect(await errorOf(db, ID.master, settings(7, 300, 50000, "'https://lelelolo.app/'"))).toBeNull();
    expect((await db.query('select refund_window_days, withholding_bps, min_payout_minor, link_base_url from affiliate_settings')).rows)
      .toEqual([{ refund_window_days: 7, withholding_bps: 300, min_payout_minor: 50000, link_base_url: 'https://lelelolo.app' }]);
    const basic = await plan('Basic');
    expect(await errorOf(db, ID.custA, `insert into affiliate_plan_rates (fee_plan_id, commission_bps) values ('${basic}', 100)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into affiliate_plan_rates (fee_plan_id, commission_bps) values ('${basic}', 100)`)).toBeNull();
  });

  it('a plan rate wins over the affiliate\'s own rate and stops after its months; without a plan rate the own rate applies', async () => {
    await referred();
    const pro = await plan('Pro');
    await as(db, ID.master, `insert into affiliate_plan_rates (fee_plan_id, commission_bps, months) values ('${pro}', 2000, 12)`);
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1', '${pro}')`);
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-2')`);
    expect((await db.query('select source, amount_minor, rate_bps from affiliate_commissions order by source')).rows)
      .toEqual([{ source: 'inv-1', amount_minor: 5980, rate_bps: 2000 }, { source: 'inv-2', amount_minor: 2990, rate_bps: 1000 }]);
    await su(`update referrals set created_at = now() - interval '13 months'`);
    expect(await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-3', '${pro}') as id`)).toEqual([{ id: null }]);
  });
});

describe('refund window, payouts and tax', () => {
  it('a commission waits for the refund window, then is approved when anyone looks', async () => {
    await referred();
    await as(db, ID.master, settings(14));
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`);
    expect(await mine(ID.custA)).toMatchObject({ status: 'approved', pending_minor: 2990, approved_minor: 0, providers: 1 });
    await su(`update affiliate_commissions set approve_after = now() - interval '1 minute'`);
    expect(await mine(ID.custA)).toMatchObject({ pending_minor: 0, approved_minor: 2990 });
  });

  it('monthly payouts withhold tax, skip balances under the minimum, never double up, and are paid with a reference', async () => {
    await referred();
    await as(db, ID.master, settings(0, 300, 5000));
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-1')`); // 2990: under the 5000 minimum
    expect(await errorOf(db, ID.custA, `select public.create_affiliate_payouts('2026-12')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.create_affiliate_payouts('12/2026')`)).toContain('2026-12');
    expect(await as(db, ID.master, `select public.create_affiliate_payouts('2026-12') as n`)).toEqual([{ n: 0 }]);
    await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 29900, 'inv-2')`); // total 5980
    expect(await as(db, ID.master, `select public.create_affiliate_payouts('2026-12') as n`)).toEqual([{ n: 1 }]);
    expect(await as(db, ID.master, `select public.create_affiliate_payouts('2026-12') as n`)).toEqual([{ n: 0 }]);
    const [p] = await as<{ id: string; gross_minor: number; withholding_minor: number; net_minor: number; status: string }>(db, ID.custA, 'select id, gross_minor, withholding_minor, net_minor, status from affiliate_payouts');
    expect(p).toMatchObject({ gross_minor: 5980, withholding_minor: 179, net_minor: 5801, status: 'due' });
    expect(await as(db, ID.custB, 'select 1 from affiliate_payouts')).toHaveLength(0);
    expect(await as(db, ID.staffA, 'select 1 from affiliate_payouts')).toHaveLength(1);
    expect(await errorOf(db, ID.master, `select public.mark_affiliate_payout_paid('${p?.id}', ' ')`)).toContain('reference');
    expect(await errorOf(db, ID.master, `select public.mark_affiliate_payout_paid('${p?.id}', 'KBank 1234')`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.mark_affiliate_payout_paid('${p?.id}', 'again')`)).toContain('already paid');
    expect(await mine(ID.custA)).toMatchObject({ paid_minor: 5980, approved_minor: 0, payouts: [{ period: '2026-12', net_minor: 5801, status: 'paid' }] });
  });

  it('payout details: only the affiliate writes them, the Master can read them, nobody else', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_my_payout_details('promptpay', 'Cust A', '0812345678', null, null)`)).toContain('affiliate not found');
    await apply(ID.custA);
    expect(await errorOf(db, ID.custA, `select public.set_my_payout_details('bank', 'Cust A', '123-4-56789-0', null, null)`)).not.toBeNull(); // bank needs a bank name
    expect(await errorOf(db, ID.custA, `select public.set_my_payout_details('promptpay', 'Cust A', '0812345678', null, '12345')`)).not.toBeNull(); // tax id is 13 digits
    expect(await errorOf(db, ID.custA, `select public.set_my_payout_details('promptpay', 'Cust A', '081 234 5678', null, '1-2345-67890-12-3')`)).toBeNull();
    expect(await as(db, ID.custA, 'select account_number, tax_id from affiliate_payout_details')).toEqual([{ account_number: '0812345678', tax_id: '1234567890123' }]);
    expect(await as(db, ID.master, 'select 1 from affiliate_payout_details')).toHaveLength(1);
    expect(await as(db, ID.staffA, 'select 1 from affiliate_payout_details')).toHaveLength(0);
    expect(await as(db, ID.custA2, 'select 1 from affiliate_payout_details')).toHaveLength(0);
    expect((await mine(ID.custA)).has_payout_details).toBe(true);
  });
});

describe('franchise referrals, what people see, flags', () => {
  it('the Master links a new franchisee to a code once; its payments earn commission', async () => {
    const c = await apply(ID.custA);
    await approve(ID.custA, 500);
    expect(await errorOf(db, ID.custA, `select public.link_franchise_referral('${ID.fB}', '${c}')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.link_franchise_referral('${ID.fB}', 'NOPE1234')`)).toContain('code not found');
    expect(await errorOf(db, ID.master, `select public.link_franchise_referral('${ID.fB}', '${c}')`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.link_franchise_referral('${ID.fB}', '${c}')`)).toContain('already has a referral');
    await as(db, ID.master, `select public.record_franchise_commission('${ID.fB}', 1000000, 'fr-1')`);
    expect(await mine(ID.custA)).toMatchObject({ franchises: 1, providers: 0, pending_minor: 50000 });
    const staffCode = await apply(ID.staffA);
    await approve(ID.staffA, 500);
    expect(await errorOf(db, ID.master, `select public.link_franchise_referral('${ID.fA}', '${staffCode}')`)).toContain('own code');
  });

  it('status, link, the code a provider used, and the public code check', async () => {
    expect(await mine(ID.custA)).toEqual({ status: 'none' });
    const c = await apply(ID.custA);
    expect(await mine(ID.custA)).toMatchObject({ status: 'waiting', code: c, link: null });
    expect(await as(db, 'anon', `select public.affiliate_code_ok('${c}') as ok`)).toEqual([{ ok: false }]);
    await approve(ID.custA);
    await as(db, ID.master, settings(14, 0, 0, "'https://lelelolo.app'"));
    expect(await mine(ID.custA)).toMatchObject({ status: 'approved', link: `https://lelelolo.app/a/${c}` });
    expect(await as(db, 'anon', `select public.affiliate_code_ok('${c.toLowerCase()}') as ok`)).toEqual([{ ok: true }]);
    expect(await as(db, ID.vendorA2, 'select public.my_referral_code() as c')).toEqual([{ c: null }]);
    await unapprove();
    await as(db, ID.vendorA2, `select public.use_referral_code('${c}')`);
    expect(await as(db, ID.vendorA2, 'select public.my_referral_code() as c')).toEqual([{ c }]);
    expect(await errorOf(db, 'anon', 'select public.my_affiliate()')).not.toBeNull();
  });

  it('no self-referral, and the first code used wins (MASTER_PLAN Release 1.1 rules)', async () => {
    await unapprove();
    const own = await apply(ID.vendorA2);
    await approve(ID.vendorA2, 1000);
    expect(await errorOf(db, ID.vendorA2, `select public.use_referral_code('${own}')`)).toContain('you cannot use your own code');
    const other = await apply(ID.custA);
    await approve(ID.custA, 1000);
    const fresh = '00000000-0000-0000-0000-0000000000a8';
    await su(`insert into profiles (id, role, franchise_id, display_name) values ('${fresh}', 'vendor', '${ID.fA}', 'New A4');
      insert into vendors (id, franchise_id, shop_name, category_id, approved, published) values ('${fresh}', '${ID.fA}', 'Shop A4', '${ID.cat}', false, false)`);
    expect(await errorOf(db, fresh, `select public.use_referral_code('${other}')`)).toBeNull();
    expect(await errorOf(db, fresh, `select public.use_referral_code('${own}')`)).toContain('you already used a code');
    expect(await as(db, fresh, 'select public.my_referral_code() as c')).toEqual([{ c: other }]);
  });
  it('more sign-ups in a day than the Master allows raises one flag; only the Master sees and settles it', async () => {
    await as(db, ID.master, settings(14, 0, 0, 'null', 1));
    const c = await referred();
    const extra = '00000000-0000-0000-0000-0000000000a7';
    await su(`insert into profiles (id, role, franchise_id, display_name) values ('${extra}', 'vendor', '${ID.fA}', 'New A3');
      insert into vendors (id, franchise_id, shop_name, category_id, approved, published) values ('${extra}', '${ID.fA}', 'Shop A3', '${ID.cat}', false, false)`);
    await as(db, extra, `select public.use_referral_code('${c}')`);
    const flags = await as<{ id: string; reason: string }>(db, ID.master, 'select id, reason from affiliate_flags');
    expect(flags.map((f) => f.reason)).toEqual(['many_signups']);
    expect(await as(db, ID.custA, 'select 1 from affiliate_flags')).toHaveLength(0);
    expect(await errorOf(db, ID.custA, `select public.resolve_affiliate_flag('${flags[0]?.id}')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.resolve_affiliate_flag('${flags[0]?.id}')`)).toBeNull();
  });
});
