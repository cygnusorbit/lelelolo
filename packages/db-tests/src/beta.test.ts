import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const master = (sql: string) => as<Record<string, unknown>>(db, ID.master, sql);
const setBeta = (open: boolean, ends = 'null', v = 'null', j = 'null', r = 'null', reward = `''`) => master(`select public.set_beta(${open}, ${ends}, ${v}, ${j}, ${r}, ${reward})`);
const founding = async (id: string) => (await db.query<{ f: string | null }>(`select founding_at as f from vendors where id = '${id}'`)).rows[0]!.f;
const approve = (id: string) => su(`update vendors set approval_status = 'approved' where id = '${id}'`);

beforeEach(async () => { db = await makeDb(); });

describe('beta settings', () => {
  it('everyone can read the label, the end date and the reward, and nothing else', async () => {
    await setBeta(true, `'2099-01-01'`, 'null', 'null', 'null', `'Free Pro months'`);
    const anon = (await as<{ i: Record<string, unknown> }>(db, 'anon', 'select public.beta_info() as i'))[0]!.i;
    expect(anon).toEqual({ open: true, ends_on: '2099-01-01', reward: 'Free Pro months' });
    expect(await errorOf(db, ID.custA, 'select * from beta_settings')).toMatch(/permission denied/);
    expect(await errorOf(db, 'anon', 'select * from beta_settings')).toMatch(/permission denied/);
  });
  it('is open by default, and closed when the Master closes it or the end date has passed', async () => {
    const open = async () => ((await as<{ i: { open: boolean } }>(db, 'anon', 'select public.beta_info() as i'))[0]!.i.open);
    expect(await open()).toBe(true);
    await setBeta(true, `'2000-01-01'`);
    expect(await open()).toBe(false);
    await setBeta(false);
    expect(await open()).toBe(false);
    await setBeta(true, `current_date`);
    expect(await open()).toBe(true); // the end date is the last open day
  });
  it('only the Master changes it, with sensible values', async () => {
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await errorOf(db, who, `select public.set_beta(false, null, null, null, null, '')`)).toMatch(/only the Master/);
    expect(await errorOf(db, 'anon', `select public.set_beta(false, null, null, null, null, '')`)).toBeTruthy();
    expect(await errorOf(db, ID.master, `select public.set_beta(true, null, -1, null, null, '')`)).toMatch(/negative/);
    expect(await errorOf(db, ID.master, `select public.set_beta(true, null, null, null, null, '${'x'.repeat(301)}')`)).toMatch(/too long/);
  });
});

describe('beta progress', () => {
  it('counts live vendors, finished jobs, repeat customers and founding vendors against the targets, for the Master only', async () => {
    await setBeta(true, 'null', '20', '100', '10', `'Reward'`);
    const p = (await as<{ p: Record<string, unknown> }>(db, ID.master, 'select public.beta_progress() as p'))[0]!.p;
    const count = async (sql: string) => Number((await db.query<{ n: string }>(sql)).rows[0]!.n);
    expect(p.vendors).toBe(await count(`select count(*) n from vendors where approved and published`));
    expect(p.jobs).toBe(await count(`select count(*) n from orders where status = 'done'`));
    expect(p.founding_vendors).toBe(await count(`select count(*) n from vendors where founding_at is not null`));
    expect(p.targets).toEqual({ vendors: 20, jobs: 100, repeat: 10 });
    expect(p.founding_reward).toBe('Reward');
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) expect(await errorOf(db, who, 'select public.beta_progress()')).toMatch(/only the Master/);
  });
  it('counts a customer as repeat only with two or more finished jobs', async () => {
    const done = (customer: string) => su(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status, proof_photo_count) values ('${ID.fA}','${customer}','${ID.vendorA}',1000,'done',1)`);
    const rep = async () => ((await as<{ p: { repeat_customers: number; jobs: number } }>(db, ID.master, 'select public.beta_progress() as p'))[0]!.p);
    const start = await rep();
    await done(ID.custA); await done(ID.custA2);
    expect(await rep()).toMatchObject({ jobs: start.jobs + 2, repeat_customers: start.repeat_customers });
    await done(ID.custA);
    expect(await rep()).toMatchObject({ jobs: start.jobs + 3, repeat_customers: start.repeat_customers + 1 });
  });
});

describe('founding vendor', () => {
  it('goes to a provider approved while the beta is open, and is on their public page', async () => {
    expect(await founding(ID.vendorB)).toBeNull();
    await approve(ID.vendorB);
    expect(await founding(ID.vendorB)).not.toBeNull();
    await su(`update vendors set published = true where id = '${ID.vendorB}'`);
    const shop = (await as<{ s: { founding: boolean } }>(db, 'anon', `select public.public_shop('${ID.vendorB}') as s`))[0]!.s;
    expect(shop.founding).toBe(true);
  });
  it('is also set when the Master approves as themselves (the trigger runs for them, not the server)', async () => {
    await as(db, ID.master, `update vendors set approval_status = 'approved' where id = '${ID.vendorB}'`);
    expect(await founding(ID.vendorB)).not.toBeNull();
  });
  it('does not go to a provider approved after the beta closed, and the existing ones keep it', async () => {
    expect(await founding(ID.vendorA)).not.toBeNull(); // approved at the start, while the beta was open
    await setBeta(false);
    await approve(ID.vendorB);
    expect(await founding(ID.vendorB)).toBeNull();
    expect(await founding(ID.vendorA)).not.toBeNull();
  });
  it('is kept when a shop is hidden and approved again, even after the beta closed', async () => {
    const first = await founding(ID.vendorA);
    await setBeta(false);
    await su(`update vendors set approval_status = 'draft' where id = '${ID.vendorA}'`);
    await approve(ID.vendorA);
    expect(await founding(ID.vendorA)).toEqual(first);
  });
  it('cannot be set or cleared by anyone, not even by an update', async () => {
    expect(await errorOf(db, ID.vendorA, `update vendors set founding_at = null where id = '${ID.vendorA}'`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.vendorB, `update vendors set founding_at = now() where id = '${ID.vendorB}'`)).toMatch(/permission denied/);
    const before = await founding(ID.vendorA);
    await su(`update vendors set founding_at = null where id = '${ID.vendorA}'`);
    expect(await founding(ID.vendorA)).toEqual(before);
    await su(`update vendors set founding_at = now() where id = '${ID.vendorB}'`);
    expect(await founding(ID.vendorB)).toBeNull();
  });
});
