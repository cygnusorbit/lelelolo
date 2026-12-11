import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const one = async <T,>(sql: string): Promise<T> => (await db.query<T>(sql)).rows[0] as T;
const rule = (action: string, audience: string, coins: number, extra = '') => su(`insert into reward_rules (action, audience, coins, xp, hold_days, once_per_user, daily_cap) values ('${action}', '${audience}', ${coins}, ${extra || '0, 0, false, null'})`);
const finish = async (order: string = ID.orderA) => {
  await su(`update orders set status = 'accepted' where id = '${order}'`);
  await su(`update orders set status = 'started' where id = '${order}'`);
  await su(`update orders set proof_photo_count = 1 where id = '${order}'`);
  await su(`update orders set status = 'done' where id = '${order}'`);
};
const progress = async (who: string) => (await as<{ p: { coins: number; pending_coins: number; xp: number; level: number } }>(db, who, `select public.my_progress() as p`))[0]!.p;

beforeEach(async () => { db = await makeDb(); await su(`update token_ledger set seen_at = now()`); });

describe('rewards: instant, held, level', () => {
  it('an instant reward lands at once with XP, shows as unseen, and goes away once seen', async () => {
    await rule('order_done', 'customer', 20, '30, 0, false, null');
    await finish();
    expect(await progress(ID.custA)).toMatchObject({ coins: 120, pending_coins: 0, xp: 30, level: 1 });
    const unseen = await as<{ id: string; amount: number }>(db, ID.custA, `select * from public.my_unseen_rewards()`);
    expect(unseen).toHaveLength(1);
    expect(unseen[0]!.amount).toBe(20);
    await as(db, ID.custA, `select public.mark_rewards_seen(array['${unseen[0]!.id}']::uuid[])`);
    expect(await as(db, ID.custA, `select * from public.my_unseen_rewards()`)).toHaveLength(0);
    expect((await as(db, ID.custA, `select * from public.my_rewards(50)`)).length).toBeGreaterThanOrEqual(2);
  });
  it('levels rise with XP', async () => {
    await rule('order_done', 'customer', 1, '450, 0, false, null');
    await finish();
    expect((await progress(ID.custA)).level).toBe(3);
  });
  it('a held reward waits, is released after its time, and is not released while a dispute is open', async () => {
    await rule('order_done', 'customer', 40, '10, 3, false, null');
    await finish();
    expect(await progress(ID.custA)).toMatchObject({ coins: 100, pending_coins: 40, xp: 0 });
    expect(await as(db, ID.custA, `select * from public.my_unseen_rewards()`)).toHaveLength(0);
    await su(`update token_ledger set release_at = now() - interval '1 minute' where status = 'pending'`);
    await as(db, ID.custA, `select public.open_dispute('${ID.orderA}', 'The work was not done')`);
    expect(await progress(ID.custA)).toMatchObject({ coins: 100, pending_coins: 40 });
    await as(db, ID.staffA, `select public.resolve_dispute('${(await one<{ id: string }>(`select id from order_disputes`)).id}', 'Looked fine', false)`);
    expect(await progress(ID.custA)).toMatchObject({ coins: 140, pending_coins: 0, xp: 10 });
  });
  it('resolving a dispute against the rewards reverses them and takes the XP back', async () => {
    await rule('order_done', 'customer', 25, '10, 0, false, null');
    await finish();
    await as(db, ID.vendorA, `select public.open_dispute('${ID.orderA}', 'Customer never paid')`);
    const d = (await one<{ id: string }>(`select id from order_disputes`)).id;
    expect(await errorOf(db, ID.custA2, `select public.resolve_dispute('${d}', null, true)`)).toMatch(/not allowed/);
    await as(db, ID.master, `select public.resolve_dispute('${d}', 'Fraud', true)`);
    expect(await progress(ID.custA)).toMatchObject({ coins: 100, xp: 0 });
    expect(await progress(ID.vendorA)).toMatchObject({ coins: 0, xp: 0 });
  });
  it('once-only and daily caps still hold, and a person cannot earn more than 20 a day', async () => {
    await rule('order_done', 'customer', 5, '0, 0, true, null');
    await finish();
    await su(`update orders set status = 'cancelled' where id = '${ID.orderA}'`).catch(() => undefined);
    expect(await progress(ID.custA)).toMatchObject({ coins: 105 });
    await su(`insert into reward_rules (action, audience, coins) values ('spam', 'customer', 1)`);
    for (let i = 0; i < 25; i += 1) await su(`select app.award('${ID.custA2}', 'spam', 'customer')`);
    expect((await one<{ n: string }>(`select count(*)::int as n from token_ledger where user_id = '${ID.custA2}' and reason = 'reward:spam'`)).n).toBe(20);
    expect((await one<{ n: string }>(`select count(*)::int as n from reward_flags where user_id = '${ID.custA2}' and reason = 'daily_limit'`)).n).toBe(1);
    expect(await as(db, ID.custA, `select * from reward_flags`)).toHaveLength(0);
    expect(await as(db, ID.staffA, `select * from reward_flags`)).toHaveLength(1);
  });
  it('disputes: only the two sides, only finished orders, one at a time', async () => {
    expect(await errorOf(db, ID.custA, `select public.open_dispute('${ID.orderA}', 'Late')`)).toMatch(/only finished orders/);
    await finish();
    expect(await errorOf(db, ID.custA2, `select public.open_dispute('${ID.orderA}', 'Mine')`)).toMatch(/order not found/);
    expect(await errorOf(db, ID.custA, `select public.open_dispute('${ID.orderA}', 'x')`)).toMatch(/say what went wrong/);
    await as(db, ID.custA, `select public.open_dispute('${ID.orderA}', 'Not good')`);
    expect(await errorOf(db, ID.vendorA, `select public.open_dispute('${ID.orderA}', 'Also')`)).toMatch(/already has an open dispute/);
    expect(await as(db, ID.vendorA, `select * from order_disputes`)).toHaveLength(1);
    expect(await as(db, ID.custA2, `select * from order_disputes`)).toHaveLength(0);
    expect(await as(db, ID.vendorB, `select * from order_disputes`)).toHaveLength(0);
  });
  it('the admin can reverse one reward and settle a flag', async () => {
    await rule('order_done', 'customer', 10, '5, 0, false, null');
    await finish();
    const id = (await one<{ id: string }>(`select id from token_ledger where reason = 'reward:order_done'`)).id;
    expect(await errorOf(db, ID.staffA, `select public.reverse_reward('${id}', 'x')`)).toMatch(/not allowed/);
    await as(db, ID.master, `select public.reverse_reward('${id}', 'Test account')`);
    expect(await progress(ID.custA)).toMatchObject({ coins: 100, xp: 0 });
    const flag = (await one<{ id: string }>(`select id from reward_flags`)).id;
    expect(await errorOf(db, ID.custA, `select public.resolve_reward_flag('${flag}')`)).toMatch(/flag not found|not allowed/);
    await as(db, ID.staffA, `select public.resolve_reward_flag('${flag}')`);
    expect(await errorOf(db, ID.staffA, `select public.resolve_reward_flag('${flag}')`)).toMatch(/flag not found/);
  });
  it('the cost report counts grants by action (master only)', async () => {
    await rule('order_done', 'customer', 10);
    await finish();
    const rows = await as<{ action: string; grants: number; coins: number }>(db, ID.master, `select * from public.reward_cost_report(30)`);
    expect(rows.find((r) => r.action === 'order_done')).toMatchObject({ grants: 1, coins: 10 });
    expect(await errorOf(db, ID.staffA, `select * from public.reward_cost_report(30)`)).toMatch(/not allowed/);
  });
});

describe('invites', () => {
  it('a provider has one stable invite code; customers have none', async () => {
    const a = (await as<{ c: string }>(db, ID.vendorA, `select public.my_invite_code() as c`))[0]!.c;
    expect(a).toMatch(/^V[0-9A-F]{7}$/);
    expect((await as<{ c: string }>(db, ID.vendorA, `select public.my_invite_code() as c`))[0]!.c).toBe(a);
    expect(await errorOf(db, ID.custA, `select public.my_invite_code()`)).toMatch(/only providers/);
  });
  it('a new provider uses a colleague code once, same franchise only, and both are rewarded after the first job', async () => {
    await su(`update vendors set profile_photo_path = 'x/p.jpg', approved = false, published = false where id = '${ID.vendorA2}'`);
    await su(`insert into reward_rules (action, audience, coins) values ('vendor_invited_first_job', 'vendor', 100) on conflict do nothing`);
    const code = (await as<{ c: string }>(db, ID.vendorA, `select public.my_invite_code() as c`))[0]!.c;
    expect(await errorOf(db, ID.vendorA, `select public.use_invite_code('${code}')`)).toMatch(/only before your shop is approved|your own code/);
    expect(await errorOf(db, ID.vendorA2, `select public.use_invite_code('NOPE')`)).toMatch(/code not found/);
    await as(db, ID.vendorA2, `select public.use_invite_code('${code.toLowerCase()}')`);
    expect(await errorOf(db, ID.vendorA2, `select public.use_invite_code('${code}')`)).toMatch(/already used/);
    await su(`update vendors set approved = true where id = '${ID.vendorA2}'`);
    await su(`insert into orders (id, franchise_id, customer_id, vendor_id, locked_price_minor) values ('00000000-0000-0000-0000-0000000000f9','${ID.fA}','${ID.custA2}','${ID.vendorA2}',1000)`);
    await finish('00000000-0000-0000-0000-0000000000f9');
    expect(await progress(ID.vendorA)).toMatchObject({ coins: 100 });
    expect(await progress(ID.vendorA2)).toMatchObject({ coins: 100 });
  });
  it('a provider from another franchise cannot use the code', async () => {
    const code = (await as<{ c: string }>(db, ID.vendorA, `select public.my_invite_code() as c`))[0]!.c;
    expect(await errorOf(db, ID.vendorB, `select public.use_invite_code('${code}')`)).toMatch(/code not found/);
  });
  it('a customer invites a handyman; the provider claims it and the customer earns coins when approved', async () => {
    await su(`update vendors set profile_photo_path = 'x/p.jpg', approved = false, published = false where id = '${ID.vendorA2}'`);
    await su(`insert into reward_rules (action, audience, coins) values ('handyman_joined', 'customer', 100) on conflict do nothing`);
    const code = (await as<{ c: string }>(db, ID.custA, `select public.invite_handyman('Somchai', '081 234 5678', 'Plumber') as c`))[0]!.c;
    expect(code).toMatch(/^H[0-9A-F]{7}$/);
    expect(await as(db, ID.custA2, `select * from handyman_invites`)).toHaveLength(0);
    expect(await errorOf(db, ID.vendorB, `select public.claim_handyman_invite('${code}')`)).toMatch(/code not found/);
    const draft = (await as<{ d: { name: string; service: string } }>(db, ID.vendorA2, `select public.claim_handyman_invite('${code}') as d`))[0]!.d;
    expect(draft).toEqual({ name: 'Somchai', service: 'Plumber' });
    expect(await errorOf(db, ID.vendorA, `select public.claim_handyman_invite('${code}')`)).toMatch(/already used/);
    expect(await progress(ID.custA)).toMatchObject({ coins: 100 });
    await su(`update vendors set approved = true where id = '${ID.vendorA2}'`);
    expect(await progress(ID.custA)).toMatchObject({ coins: 200 });
    expect(await one(`select status from handyman_invites`)).toEqual({ status: 'joined' });
  });
  it('handyman invites are limited and checked', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.invite_handyman('A', '0812345678', 'x')`)).toMatch(/only customers/);
    expect(await errorOf(db, ID.custA, `select public.invite_handyman('', '0812345678', 'x')`)).toMatch(/enter the name/);
    expect(await errorOf(db, ID.custA, `select public.invite_handyman('A', 'abc', 'x')`)).toMatch(/valid phone/);
    for (let i = 0; i < 5; i += 1) await as(db, ID.custA, `select public.invite_handyman('A${i}', '0812345678', 'x')`);
    expect(await errorOf(db, ID.custA, `select public.invite_handyman('Z', '0812345678', 'x')`)).toMatch(/too many invites today/);
  });
});

describe('unmet demand', () => {
  it('stores no person and only a coarse place, and only staff read the summary', async () => {
    await as(db, ID.custA, `select public.log_unmet_demand('${ID.cat}', ' Roof Repair ', 13.756331, 100.501762)`);
    await as(db, ID.custA, `select public.log_unmet_demand('${ID.cat}', 'roof repair', 13.7561, 100.5009)`);
    const raw = await one<{ cell_lat: number; cell_lng: number; term: string }>(`select cell_lat, cell_lng, term from unmet_demand limit 1`);
    expect(raw.term).toBe('roof repair');
    expect(Number(raw.cell_lat.toFixed(2))).toBe(13.75);
    expect(Number(raw.cell_lng.toFixed(2))).toBe(100.5);
    expect(Object.keys(raw)).not.toContain('user_id');
    const rows = await as<{ searches: number }>(db, ID.staffA, `select * from public.most_wanted('${ID.fA}', 30)`);
    expect(rows).toHaveLength(1);
    expect(rows[0]!.searches).toBe(2);
    expect(await errorOf(db, ID.staffA, `select * from public.most_wanted('${ID.fB}', 30)`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select * from unmet_demand`)).not.toBeNull();
    expect(await errorOf(db, 'anon', `select public.log_unmet_demand(null, 'x', null, null)`)).not.toBeNull();
  });
});

describe('deletion requests (admin)', () => {
  it('only the master can finish a request, and only an open one', async () => {
    await as(db, ID.custA, `select public.request_account_deletion()`);
    expect(await errorOf(db, ID.staffA, `select public.handle_deletion_request('${ID.custA}', 'done')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.master, `select public.handle_deletion_request('${ID.custA}', 'maybe')`)).toMatch(/unknown status/);
    await as(db, ID.master, `select public.handle_deletion_request('${ID.custA}', 'done')`);
    expect(await one(`select status from deletion_requests where user_id = '${ID.custA}'`)).toEqual({ status: 'done' });
    expect(await errorOf(db, ID.master, `select public.handle_deletion_request('${ID.custA}', 'done')`)).toMatch(/request not found/);
  });
});
