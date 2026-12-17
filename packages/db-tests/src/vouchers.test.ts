import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const make = (who: string, price = 40, stock = 'null', limit = 1, ends = 'null') =>
  as<{ id: string }>(db, who, `select public.save_voucher(null, 'Free tap check', ${price}, ${stock}, ${limit}, 30, ${ends}, true) as id`);
const coins = async (who: string) => Number((await as<{ p: { coins: number } }>(db, who, 'select public.my_progress() as p'))[0]!.p.coins);

describe('coin vouchers', () => {
  it('only a vendor can create one; a vendor cannot edit another vendor\'s', async () => {
    expect(await errorOf(db, ID.custA, `select public.save_voucher(null, 'X', 10, null, 1, 30, null, true)`)).toContain('only a vendor');
    const [v] = await make(ID.vendorA);
    expect(await errorOf(db, ID.vendorA2, `select public.save_voucher('${v!.id}', 'Hijack', 10, null, 1, 30, null, true)`)).toContain('voucher not found');
    expect(await errorOf(db, ID.vendorA, `select public.save_voucher(null, '', 10, null, 1, 30, null, true)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.save_voucher(null, 'Free', 0, null, 1, 30, null, true)`)).not.toBeNull();
  });
  it('a customer claims with coins: the coins leave, a code appears, and the limit of one per person holds', async () => {
    const [v] = await make(ID.vendorA, 40);
    expect(await coins(ID.custA)).toBe(100);
    const [c] = await as<{ r: { code: string } }>(db, ID.custA, `select public.claim_voucher('${v!.id}') as r`);
    expect(c!.r.code).toMatch(/^[0-9A-F]{10}$/);
    expect(await coins(ID.custA)).toBe(60);
    expect(await errorOf(db, ID.custA, `select public.claim_voucher('${v!.id}')`)).toContain('most of this voucher');
    expect(await coins(ID.custA)).toBe(60);
  });
  it('not enough coins, sold out, own voucher and ended vouchers are refused and take no coins', async () => {
    const [dear] = await make(ID.vendorA, 500);
    expect(await errorOf(db, ID.custA, `select public.claim_voucher('${dear!.id}')`)).toContain('not enough coins');
    const [one] = await make(ID.vendorA, 10, '1');
    await as(db, ID.custA, `select public.claim_voucher('${one!.id}')`);
    expect(await errorOf(db, ID.custB, `select public.claim_voucher('${one!.id}')`)).toContain('sold out');
    expect(await errorOf(db, ID.vendorA, `select public.claim_voucher('${one!.id}')`)).toContain('own voucher');
    expect(await as(db, ID.custB, `select stock from vouchers where id = '${one!.id}'`)).toEqual([{ stock: 0 }]);
    const [gone] = await make(ID.vendorA, 10, 'null', 1, `now() + interval '1 second'`);
    await db.exec(`reset role; update vouchers set ends_at = now() - interval '1 day' where id = '${gone!.id}'`);
    expect(await errorOf(db, ID.custB, `select public.claim_voucher('${gone!.id}')`)).toContain('not available');
    expect(await coins(ID.custB)).toBe(50);
  });
  it('only the making vendor redeems, once, before it expires', async () => {
    const [v] = await make(ID.vendorA, 40);
    const [c] = await as<{ r: { code: string; id: string } }>(db, ID.custA, `select public.claim_voucher('${v!.id}') as r`);
    const code = c!.r.code;
    expect(await errorOf(db, ID.vendorA2, `select public.redeem_voucher('${code}')`)).toContain('code not found');
    expect(await errorOf(db, ID.custA, `select public.redeem_voucher('${code}')`)).toContain('code not found');
    expect(await errorOf(db, ID.vendorA, `select public.redeem_voucher(' ${code.toLowerCase()} ')`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.redeem_voucher('${code}')`)).toContain('already used');
    const [d] = await make(ID.vendorA, 10);
    const [c2] = await as<{ r: { code: string; id: string } }>(db, ID.custB, `select public.claim_voucher('${d!.id}') as r`);
    await db.exec(`reset role; update voucher_claims set expires_at = now() - interval '1 day' where id = '${c2!.r.id}'`);
    expect(await errorOf(db, ID.vendorA, `select public.redeem_voucher('${c2!.r.code}')`)).toContain('expired');
  });
  it('people see only their own claims; the vendor sees the claims of their vouchers; nobody writes directly', async () => {
    const [v] = await make(ID.vendorA, 10);
    await as(db, ID.custA, `select public.claim_voucher('${v!.id}')`);
    expect(await as(db, ID.custA, 'select id from voucher_claims')).toHaveLength(1);
    expect(await as(db, ID.custB, 'select id from voucher_claims')).toHaveLength(0);
    expect(await as(db, ID.vendorA, 'select id from voucher_claims')).toHaveLength(1);
    expect(await as(db, ID.vendorA2, 'select id from voucher_claims')).toHaveLength(0);
    expect(await errorOf(db, ID.custA, `update voucher_claims set status = 'redeemed', redeemed_at = now()`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into vouchers (vendor_id, title, coin_price) values ('${ID.vendorA}', 'x', 1)`)).not.toBeNull();
  });
});

describe('ways to earn', () => {
  it('a customer sees the active customer rules only, not the vendor ones or switched-off ones', async () => {
    await db.exec(`select set_config('request.jwt.claim.sub', '', false); insert into reward_rules (action, audience, coins, xp, hold_days, once_per_user, daily_cap) values
      ('rule_a', 'customer', 20, 0, 0, false, null), ('rule_b', 'vendor', 50, 0, 0, false, null);
      insert into reward_rules (action, audience, coins, active) values ('rule_c', 'customer', 99, false)`);
    const rows = await as<{ action: string; coins: number }>(db, ID.custA, 'select * from public.ways_to_earn()');
    const names = rows.map((r) => r.action);
    expect(names).toContain('rule_a');
    expect(names).not.toContain('rule_b');
    expect(names).not.toContain('rule_c');
  });
});
