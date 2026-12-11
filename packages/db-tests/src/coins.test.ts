import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const coinSetUp = () => su(`insert into token_types (code, name) values ('COIN', 'Coins') on conflict do nothing`);
const finish = async (order: string = ID.orderA) => {
  await su(`update orders set status = 'accepted' where id = '${order}'`);
  await su(`update orders set status = 'started' where id = '${order}'`);
  await su(`update orders set proof_photo_count = 1 where id = '${order}'`);
  await su(`update orders set status = 'done' where id = '${order}'`);
};
type Progress = { coins: number; coins_value_minor: number | null; currency: string; badges: { code: string; name_th: string }[] };
const progress = async (who: string) => (await as<{ p: Progress }>(db, who, `select public.my_progress() as p`))[0]!.p;
const ledger = async (who: string) => (await db.query<{ amount: number; fiat_value_minor: number }>(`select amount, fiat_value_minor from token_ledger where user_id = '${who}' and reason like 'reward:%' order by created_at`)).rows;
const rule = (cols: string, vals: string) => su(`insert into reward_rules (action, audience, ${cols}) values (${vals})`);
const newOrder = async (price: number): Promise<string> =>
  (await db.query<{ id: string }>(`insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${ID.custA}','${ID.vendorA}',${price}) returning id`)).rows[0]?.id ?? '';

beforeEach(async () => { db = await makeDb(); await coinSetUp(); });

describe('coin value', () => {
  it('only the Master sets the rate; it cannot start in the past; a future rate can be removed, a started one cannot', async () => {
    expect(await errorOf(db, ID.staffA, `select public.set_coin_rate(100, 100)`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select public.set_coin_rate(100, 100)`)).toMatch(/not allowed/);
    expect(await errorOf(db, 'anon', `select public.set_coin_rate(100, 100)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_coin_rate(0, 100)`)).toMatch(/out of range/);
    expect(await errorOf(db, ID.master, `select public.set_coin_rate(100, 100, now() - interval '1 day')`)).toMatch(/past/);
    expect(await errorOf(db, ID.master, `select public.set_coin_rate(100, 100)`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_coin_rate(100, 200, now() + interval '7 days')`)).toBeNull();
    const rates = (await db.query<{ id: string; started: boolean }>(`select id, starts_at <= now() as started from token_rates order by starts_at`)).rows;
    expect(await errorOf(db, ID.master, `select public.cancel_coin_rate('${rates[0]?.id}')`)).toMatch(/has not started/);
    expect(await errorOf(db, ID.master, `select public.cancel_coin_rate('${rates[1]?.id}')`)).toBeNull();
    expect(await errorOf(db, ID.custA, `insert into token_rates (token_type_id, tokens, fiat_minor) select id, 1, 1 from token_types`)).not.toBeNull();
  });

  it('a reward records its baht value when it is earned; earlier rewards keep 0; progress shows the value only once a rate exists', async () => {
    await rule('coins', `'order_done', 'customer', 250`);
    await finish();
    expect(await ledger(ID.custA)).toEqual([{ amount: 250, fiat_value_minor: 0 }]);
    expect((await progress(ID.custA)).coins_value_minor).toBeNull();
    await as(db, ID.master, `select public.set_coin_rate(100, 100)`); // 100 coins = 1 THB
    await su(`update orders set status = 'done' where id = '${ID.orderB}'`).catch(() => undefined);
    const second = await newOrder(5000);
    await finish(second);
    expect(await ledger(ID.custA)).toEqual([{ amount: 250, fiat_value_minor: 0 }, { amount: 250, fiat_value_minor: 250 }]);
    const p = await progress(ID.custA);
    expect(p.coins).toBe(600); // 100 seeded + 2 x 250
    expect(p.coins_value_minor).toBe(600);
    expect(p.currency).toBe('THB');
  });

  it('a rate that starts later does not count yet, and values round down to whole satang', async () => {
    await as(db, ID.master, `select public.set_coin_rate(3, 1)`);
    await as(db, ID.master, `select public.set_coin_rate(1, 100, now() + interval '1 day')`);
    const v = (await db.query<{ v: number }>(`select app.token_value_minor(id, 10, 'THB', now()) as v from token_types where code = 'COIN'`)).rows[0]?.v;
    expect(v).toBe(3);
  });
});

describe('reward rule conditions', () => {
  it('minimum order value', async () => {
    await rule('coins, min_order_minor', `'order_done', 'customer', 40, 50000`);
    await finish(); // 30000: too small
    const big = await newOrder(80000);
    await finish(big);
    expect((await ledger(ID.custA)).map((l) => l.amount)).toEqual([40]);
  });

  it('dates: a rule that has not started or has ended gives nothing', async () => {
    await rule('coins, starts_at', `'order_done', 'customer', 40, now() + interval '1 day'`);
    await finish();
    expect(await ledger(ID.custA)).toEqual([]);
    await su(`update reward_rules set starts_at = now() - interval '2 days', ends_at = now() - interval '1 day'`);
    await finish(await newOrder(1000));
    expect(await ledger(ID.custA)).toEqual([]);
    expect(await errorOf(db, ID.master, `update reward_rules set ends_at = starts_at - interval '1 hour'`)).not.toBeNull();
  });

  it('the rule for the person\'s own area wins over the rule for every area', async () => {
    await rule('coins', `'order_done', 'customer', 10`);
    await rule('coins, franchise_id', `'order_done', 'customer', 99, '${ID.fA}'`);
    await finish();
    expect((await ledger(ID.custA)).map((l) => l.amount)).toEqual([99]);
    await su(`update orders set status = 'accepted' where id = '${ID.orderB}'; update orders set status = 'started' where id = '${ID.orderB}'; update orders set proof_photo_count = 1 where id = '${ID.orderB}'; update orders set status = 'done' where id = '${ID.orderB}'`);
    expect((await ledger(ID.custB)).map((l) => l.amount)).toEqual([10]);
  });

  it('weekly cap and total budget', async () => {
    await rule('coins, weekly_cap', `'order_done', 'customer', 5, 2`);
    for (let i = 0; i < 3; i += 1) await finish(await newOrder(1000));
    expect((await ledger(ID.custA)).length).toBe(2);
    await su(`delete from token_ledger where reason like 'reward:%'; delete from reward_rules`);
    await rule('coins, budget_coins', `'order_done', 'customer', 40, 100`);
    for (let i = 0; i < 4; i += 1) await finish(await newOrder(1000));
    expect((await ledger(ID.custA)).map((l) => l.amount)).toEqual([40, 40]);
  });

  it('minimum rating: review rewards check the stars of that order', async () => {
    await rule('coins, min_rating', `'review_written', 'customer', 30, 4`);
    await finish();
    await as(db, ID.custA, `select public.submit_review('${ID.orderA}', 3, 'ok', array[]::text[], array[]::text[])`);
    expect(await ledger(ID.custA)).toEqual([]);
    const second = await newOrder(1000);
    await finish(second);
    await as(db, ID.custA, `select public.submit_review('${second}', 5, 'great', array[]::text[], array[]::text[])`);
    expect((await ledger(ID.custA)).map((l) => l.amount)).toEqual([30]);
  });

  it('a rule must give something; one active rule per action, audience and area', async () => {
    expect(await errorOf(db, ID.master, `insert into reward_rules (action, audience, coins) values ('order_done', 'customer', 0)`)).not.toBeNull();
    await rule('coins', `'order_done', 'customer', 10`);
    expect(await errorOf(db, ID.master, `insert into reward_rules (action, audience, coins) values ('order_done', 'customer', 20)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into reward_rules (action, audience, coins, franchise_id) values ('order_done', 'customer', 20, '${ID.fA}')`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `insert into reward_rules (action, audience, coins, franchise_id) values ('order_done', 'vendor', 20, '${ID.fA}')`)).not.toBeNull();
  });
});

describe('badges', () => {
  it('the Master sets badges up; a rule gives one once; progress lists it; nobody else can give or see another person\'s badges', async () => {
    expect(await errorOf(db, ID.staffA, `insert into badges (code, name_en, name_th) values ('regular', 'Regular', 'ขาประจำ')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into badges (code, name_en, name_th, icon) values ('regular', 'Regular', 'ขาประจำ', 'star')`)).toBeNull();
    expect(await errorOf(db, ID.master, `insert into badges (code, name_en, name_th) values ('Bad Code', 'x', 'x')`)).not.toBeNull();
    await rule('coins, badge_code', `'order_done', 'customer', 0, 'regular'`);
    await finish();
    await finish(await newOrder(1000));
    expect(await ledger(ID.custA)).toEqual([]);
    const p = await progress(ID.custA);
    expect(p.badges.map((b) => b.code)).toEqual(['regular']);
    expect(p.badges[0]?.name_th).toBe('ขาประจำ');
    expect(await as(db, ID.custB, `select * from user_badges`)).toEqual([]);
    expect(await errorOf(db, ID.custA, `insert into user_badges (user_id, badge_code) values ('${ID.custA}', 'regular')`)).not.toBeNull();
    await su(`update badges set active = false`);
    expect((await progress(ID.custA)).badges).toEqual([]);
  });
});
