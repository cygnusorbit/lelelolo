import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const run = async (sql: string) => { await su('reset role'); return (await db.query<{ r: unknown }>(sql)).rows[0]!.r; };
const T0 = '2026-12-01T00:00:00Z';
const count = async (sql: string) => Number((await db.query<{ n: string }>(sql)).rows[0]!.n);
const stage = async () => (await as<{ m: { unpaid_stage: number; unpaid_days: number | null } }>(db, ID.staffA, 'select public.my_franchise_billing() as m'))[0]!.m;
const failedFor = (days: number) => su(`update billing_failures set first_failed_at = now() - interval '${days} days'`);
const sweep = async () => Number(await run('select app.sweep_unpaid_franchises() as r'));
const notices = (title: string) => count(`select count(*) as n from notifications where user_id = '${ID.staffA}' and title = '${title}'`);
const campaign = () => `select public.create_campaign('${ID.fA}', 'Hardware shops', 'sms', 'en', null, null)`;
const approveA2 = (who: string) => as(db, who, `update vendors set approval_status = 'approved' where id = '${ID.vendorA2}'`);
const brandRows = async () => (await as(db, ID.staffA, 'select * from public.get_brand()')).length;

/** Billing is on; franchise A (white-label) has a plan and one invoice that did not go through. */
beforeEach(async () => {
  db = await makeDb();
  await as(db, ID.master, `select public.set_franchise_prices(49900, 'price_std', 149900, 'price_wl')`);
  await su(`update pro_settings set everyone_pro = false; update franchises set plan = 'white_label' where id = '${ID.fA}'`);
  await as(db, ID.master, `select public.set_billing_settings(true, 29900, 'THB', 'price_pro', null)`);
  await run(`select public.billing_apply_franchise_subscription('evt_f1', '${T0}', 'fsub_1', 'cus_f1', '${ID.fA}', 'active', now() + interval '30 days', false) as r`);
  await run(`select public.billing_apply_invoice('evt_i1', 'in_1', 'cus_f1', 149900, 'thb', false, null) as r`);
  await su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);
});

describe('unpaid franchise ladder', () => {
  it('climbs with the days since the first failed payment', async () => {
    expect(await stage()).toMatchObject({ unpaid_stage: 1, unpaid_days: 0 });
    await failedFor(7); expect((await stage()).unpaid_stage).toBe(2);
    await failedFor(14); expect((await stage()).unpaid_stage).toBe(3);
    await failedFor(30); expect((await stage()).unpaid_stage).toBe(4);
    await su('select 1'); await failedFor(6); expect((await stage()).unpaid_stage).toBe(1);
  });

  it('a second failed try of the same invoice does not restart the clock', async () => {
    await failedFor(10);
    await run(`select public.billing_apply_invoice('evt_i1b', 'in_1', 'cus_f1', 149900, 'thb', false, null) as r`);
    expect(await stage()).toMatchObject({ unpaid_stage: 2, unpaid_days: 10 });
  });

  it('stage 3 hands branding back and pauses campaigns; customers, orders and the Master are not touched', async () => {
    expect(await brandRows()).toBe(1);
    expect(await errorOf(db, ID.staffA, campaign())).toBeNull();
    await failedFor(14);
    expect(await brandRows()).toBe(0);
    expect(await errorOf(db, ID.staffA, campaign())).toContain('overdue');
    expect(await errorOf(db, ID.master, campaign())).toBeNull();
    expect(await errorOf(db, ID.master, `select public.create_campaign('${ID.fB}', 'x', 'sms', 'en', null, null)`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.set_franchise_brand('${ID.fA}', 'Name', null, null)`)).not.toBeNull();
  });

  it('stage 3 still lets new providers be approved; stage 4 stops it, and the Master can still approve', async () => {
    await failedFor(14);
    await approveA2(ID.staffA);
    expect(await count(`select count(*) as n from vendors where id = '${ID.vendorA2}' and approval_status = 'approved'`)).toBe(1);
    await su(`alter table vendors disable trigger vendors_rules; update vendors set approved = false, approval_status = 'pending' where id = '${ID.vendorA2}'; alter table vendors enable trigger vendors_rules`);
    await failedFor(30);
    await expect(approveA2(ID.staffA)).rejects.toThrow(/overdue/);
    await approveA2(ID.master);
    expect(await count(`select count(*) as n from vendors where id = '${ID.vendorA2}' and approval_status = 'approved'`)).toBe(1);
  });

  it('paying the invoice brings everything back at once', async () => {
    await failedFor(31);
    expect((await stage()).unpaid_stage).toBe(4);
    await run(`select public.billing_apply_invoice('evt_i2', 'in_1', 'cus_f1', 149900, 'thb', true, null) as r`);
    expect(await stage()).toMatchObject({ unpaid_stage: 0, unpaid_days: null });
    expect(await brandRows()).toBe(1);
    expect(await errorOf(db, ID.staffA, campaign())).toBeNull();
  });

  it('tells franchise staff once per stage, and starts again after a later failure', async () => {
    expect(await sweep()).toBe(0);
    await failedFor(8);
    expect(await sweep()).toBe(1);
    expect(await sweep()).toBe(0);
    expect(await notices('Your franchise plan is overdue')).toBe(1);
    const od = await db.query<{ body: string; body_th: string; data: { messageKey: string } }>(`select body, (select r.body from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as body_th, data from notifications where user_id = '${ID.staffA}' and title = 'Your franchise plan is overdue'`);
    expect(od.rows[0]!.body).toMatch(/^Please pay in Plan and billing\. After \d+ days your own branding/);
    expect(od.rows[0]!.body_th).toMatch(/หลังจาก \d+ วัน/);
    expect(od.rows[0]!.data.messageKey).toBe('franchise.unpaid_overdue');
    await failedFor(15); expect(await sweep()).toBe(1);
    await failedFor(40); expect(await sweep()).toBe(1);
    expect(await sweep()).toBe(0);
    expect(await notices('Some franchise extras are paused')).toBe(1);
    expect(await notices('Approving new providers is paused')).toBe(1);
    await run(`select public.billing_apply_invoice('evt_i2', 'in_1', 'cus_f1', 149900, 'thb', true, null) as r`);
    await sweep();
    expect(await count('select count(*) as n from franchise_unpaid_state')).toBe(0);
  });

  it('does nothing while billing is off, while the rule is off, for the Master franchise, or for an excused franchise', async () => {
    await failedFor(40);
    expect((await stage()).unpaid_stage).toBe(4);
    await as(db, ID.master, `select public.set_unpaid_exception('${ID.fA}', true, 'paying by bank transfer')`);
    expect((await stage()).unpaid_stage).toBe(0);
    expect(await brandRows()).toBe(1);
    await as(db, ID.master, `select public.set_unpaid_exception('${ID.fA}', false, null)`);
    expect((await stage()).unpaid_stage).toBe(4);
    await as(db, ID.master, `select public.set_unpaid_rule(false, 7, 14, 30)`);
    expect((await stage()).unpaid_stage).toBe(0);
    await as(db, ID.master, `select public.set_unpaid_rule(true, 7, 14, 30)`);
    await su(`update billing_settings set billing_on = false`);
    expect((await stage()).unpaid_stage).toBe(0);
  });

  it('only the Master sets the rule or an exception, and the day counts must grow', async () => {
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) {
      expect(await errorOf(db, who, `select public.set_unpaid_rule(true, 3, 6, 9)`)).toContain('only the Master');
      expect(await errorOf(db, who, `select public.set_unpaid_exception('${ID.fA}', true, null)`)).toContain('only the Master');
      expect(await errorOf(db, who, `select public.get_unpaid_franchises()`)).toContain('only the Master');
    }
    expect(await errorOf(db, ID.master, `select public.set_unpaid_rule(true, 14, 7, 30)`)).toContain('must grow');
    expect(await errorOf(db, ID.master, `select public.set_unpaid_rule(true, 7, 14, 400)`)).toContain('must grow');
    expect(await errorOf(db, ID.master, `select public.set_unpaid_rule(true, 3, 6, 9)`)).toBeNull();
    await failedFor(7);
    expect((await stage()).unpaid_stage).toBe(3);
  });

  it('the Master list shows unpaid franchises with their stage, amount and excuse', async () => {
    await failedFor(15);
    const list = (await as<{ r: { enabled: boolean; warn_days: number; rows: Record<string, unknown>[] } }>(db, ID.master, 'select public.get_unpaid_franchises() as r'))[0]!.r;
    expect(list).toMatchObject({ enabled: true, warn_days: 7, rows: [{ franchise_id: ID.fA, plan: 'white_label', days: 15, stage: 3, amount_minor: 149900, excused: false }] });
    expect(String(list.rows[0]!['currency']).toLowerCase()).toBe('thb');
    await as(db, ID.master, `select public.set_unpaid_exception('${ID.fA}', true, 'bank transfer')`);
    const again = (await as<{ r: { rows: Record<string, unknown>[] } }>(db, ID.master, 'select public.get_unpaid_franchises() as r'))[0]!.r;
    expect(again.rows[0]).toMatchObject({ stage: 0, excused: true, note: 'bank transfer' });
  });
});
