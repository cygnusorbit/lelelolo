import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const run = async (sql: string) => { await su('reset role'); return (await db.query<{ r: unknown }>(sql)).rows[0]!.r; };
const unapprove = () => su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);
const count = async (sql: string) => Number((await db.query<{ n: string }>(sql)).rows[0]!.n);
/** 3 December, Bangkok time: inside the first week, so the job acts for November. */
const EARLY = '2026-12-03T05:00:00Z';
const LATE = '2026-12-20T05:00:00Z';
const auto = (at = EARLY) => run(`select app.run_auto_payouts('${at}') as r`);
const details = (who: string) => as(db, who, `select public.set_my_payout_details('promptpay', 'Cathy Customer', '0812345678', null, null)`);

/** custA is an approved affiliate (10%), provider A2 signed up with the code and paid 1,000.00, so 100.00 is approved at once (refund window 0). Tax withheld is 3%. */
const earned = async () => {
  await unapprove();
  const code = (await as<{ c: string }>(db, ID.custA, 'select public.apply_affiliate() as c'))[0]!.c;
  await as(db, ID.master, `select public.approve_affiliate('${ID.custA}', 1000)`);
  await as(db, ID.vendorA2, `select public.use_referral_code('${code}')`);
  await as(db, ID.master, `select public.set_affiliate_settings(0, 300, 0, null, 10)`);
  await as(db, ID.master, `select public.record_commission('${ID.vendorA2}', 100000, 'src1', null)`);
};

beforeEach(async () => { db = await makeDb(); });

describe('automatic affiliate payouts', () => {
  it('waits for payout details, then makes one payout with tax withheld and tells the affiliate', async () => {
    await earned();
    expect(await auto()).toBe(0);
    expect(await count('select count(*) as n from affiliate_payouts')).toBe(0);
    const ready = (await as<{ r: { blocked: { reason: string; amount_minor: number }[] } }>(db, ID.master, 'select public.get_payout_readiness() as r'))[0]!.r;
    expect(ready.blocked).toMatchObject([{ reason: 'no_details', amount_minor: 10000 }]);
    await details(ID.custA);
    expect(await auto()).toBe(1);
    expect((await db.query('select period, gross_minor, withholding_minor, net_minor, status from affiliate_payouts')).rows).toEqual([{ period: '2026-11', gross_minor: 10000, withholding_minor: 300, net_minor: 9700, status: 'due' }]);
    expect(await count(`select count(*) as n from notifications where user_id = '${ID.custA}' and title = 'Your payout is being prepared'`)).toBe(1);
    expect((await db.query<{ body: string; body_th: string }>(`select body, (select r.body from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as body_th from notifications where user_id = '${ID.custA}' and title = 'Your payout is being prepared'`)).rows).toEqual([{ body: 'Your commission for 2026-11 (97.00 after tax) is due. You will get a notice when it is paid.', body_th: 'ค่าคอมมิชชันเดือน 2026-11 (97.00 หลังหักภาษี) ถึงกำหนดจ่ายแล้ว คุณจะได้รับแจ้งเมื่อจ่ายเรียบร้อย' }]);
    expect(await auto()).toBe(0);
    expect(await count('select count(*) as n from affiliate_payouts')).toBe(1);
  });

  it('skips an affiliate with an open flag until the Master settles it', async () => {
    await earned(); await details(ID.custA);
    await su(`insert into affiliate_flags (affiliate_id, reason, detail) values ('${ID.custA}', 'manual', 'check')`);
    expect(await auto()).toBe(0);
    expect((await as<{ r: { blocked: { reason: string }[] } }>(db, ID.master, 'select public.get_payout_readiness() as r'))[0]!.r.blocked).toMatchObject([{ reason: 'flagged' }]);
    await su(`update affiliate_flags set resolved_at = now()`);
    expect(await auto()).toBe(1);
  });

  it('acts only in the first week of the month and only while switched on; only the Master switches it', async () => {
    await earned(); await details(ID.custA);
    expect(await auto(LATE)).toBe(0);
    expect(await errorOf(db, ID.custA, 'select public.set_auto_payouts(false)')).toContain('only the master');
    expect(await errorOf(db, ID.staffA, 'select public.set_auto_payouts(false)')).toContain('only the master');
    expect(await errorOf(db, ID.master, 'select public.set_auto_payouts(false)')).toBeNull();
    expect(await auto()).toBe(0);
    expect(await errorOf(db, ID.master, 'select public.set_auto_payouts(true)')).toBeNull();
    expect(await auto()).toBe(1);
  });

  it('the Master can still make payouts by hand, even for someone without details', async () => {
    await earned();
    expect(await run(`select public.create_affiliate_payouts('2026-11') as r`).catch(() => null)).toBeNull();
    const made = (await as<{ n: number }>(db, ID.master, `select public.create_affiliate_payouts('2026-11') as n`))[0]!.n;
    expect(made).toBe(1);
    expect(await errorOf(db, ID.custA, `select public.create_affiliate_payouts('2026-11')`)).toContain('only the master');
  });

  it('marks every due payout paid with one reference, pays the commissions and tells the affiliate', async () => {
    await earned(); await details(ID.custA); await auto();
    expect(await errorOf(db, ID.custA, `select public.mark_all_affiliate_payouts_paid('BANK-1')`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.mark_all_affiliate_payouts_paid('  ')`)).toContain('reference');
    expect((await as<{ n: number }>(db, ID.master, `select public.mark_all_affiliate_payouts_paid('BANK-1') as n`))[0]!.n).toBe(1);
    expect((await db.query('select status, reference from affiliate_payouts')).rows).toEqual([{ status: 'paid', reference: 'BANK-1' }]);
    expect(await count(`select count(*) as n from affiliate_commissions where status = 'paid'`)).toBe(1);
    expect(await count(`select count(*) as n from notifications where user_id = '${ID.custA}' and title = 'Your payout has been paid'`)).toBe(1);
    expect((await db.query<{ body: string }>(`select body from notifications where user_id = '${ID.custA}' and title = 'Your payout has been paid'`)).rows).toEqual([{ body: 'Your payout for 2026-11 (97.00) was sent. Reference: BANK-1' }]);
    expect((await as<{ n: number }>(db, ID.master, `select public.mark_all_affiliate_payouts_paid('BANK-2') as n`))[0]!.n).toBe(0);
  });

  it('marking one payout paid also tells the affiliate', async () => {
    await earned(); await details(ID.custA); await auto();
    const id = (await db.query<{ id: string }>('select id from affiliate_payouts')).rows[0]!.id;
    expect(await errorOf(db, ID.master, `select public.mark_affiliate_payout_paid('${id}', 'BANK-9')`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.mark_affiliate_payout_paid('${id}', 'BANK-9')`)).toContain('already paid');
    expect(await count(`select count(*) as n from notifications where user_id = '${ID.custA}' and title = 'Your payout has been paid'`)).toBe(1);
  });
});
