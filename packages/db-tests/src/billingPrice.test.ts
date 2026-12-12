import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const run = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return (await db.query<{ r: Record<string, unknown> }>(sql)).rows[0]!.r; };
const apply = (plan: string, amount: number | string = 900, id = `'price_new1'`, who: string = ID.master) =>
  `select public.billing_apply_price('${who}', '${plan}', ${amount}, ${id}) as r`;

beforeEach(async () => { db = await makeDb(); });

describe('setting a plan price from the website', () => {
  it('the apps cannot call the server-only functions', async () => {
    for (const who of [ID.master, ID.staffA, ID.vendorA, 'anon']) {
      expect(await errorOf(db, who, apply('pro'))).toMatch(/permission denied/);
      expect(await errorOf(db, who, `select public.billing_price_info('${ID.master}', 'pro')`)).toMatch(/permission denied/);
    }
    expect(await errorOf(db, ID.vendorA, 'select * from billing_price_history')).toMatch(/permission denied/);
  });
  it('price info is for the Master only, and says the currency and the current Price id', async () => {
    await as(db, ID.master, `select public.set_billing_settings(false, 29900, 'USD', 'price_pro1', null)`);
    expect(await run(`select public.billing_price_info('${ID.master}', 'pro') as r`)).toEqual({ is_master: true, currency: 'USD', price_id: 'price_pro1' });
    expect(await run(`select public.billing_price_info('${ID.master}', 'standard') as r`)).toEqual({ is_master: true, currency: 'USD', price_id: null });
    expect(await run(`select public.billing_price_info('${ID.staffA}', 'pro') as r`)).toEqual({ is_master: false });
    await expect(db.query(`select public.billing_price_info('${ID.master}', 'gold')`)).rejects.toThrow(/unknown plan/);
  });
  it('saves each plan\'s price and id in its own place, and keeps a history', async () => {
    await run(apply('pro', 900, `'price_p'`));
    await run(apply('standard', 1500, `'price_s'`));
    await run(apply('white_label', 4500, `'price_w'`));
    const s = (await as<{ s: Record<string, unknown> }>(db, ID.master, 'select public.get_billing_settings() as s'))[0]!.s;
    expect(s).toMatchObject({ pro_price_minor: 900, stripe_price_id: 'price_p', std_price_minor: 1500, std_price_id: 'price_s', wl_price_minor: 4500, wl_price_id: 'price_w' });
    await run(apply('pro', 1000, `'price_p2'`));
    expect((await db.query('select plan, amount_minor, stripe_price_id from billing_price_history order by set_at, amount_minor')).rows.map((r) => (r as { stripe_price_id: string }).stripe_price_id))
      .toEqual(['price_p', 'price_s', 'price_w', 'price_p2']);
  });
  it('refuses anyone but the Master, bad amounts, bad ids and unknown plans', async () => {
    await expect(db.query(apply('pro', 900, `'price_x'`, ID.staffA))).rejects.toThrow(/only the Master/);
    await expect(db.query(apply('pro', 0))).rejects.toThrow(/more than zero/);
    await expect(db.query(apply('pro', 900, `'nope'`))).rejects.toThrow(/looks wrong/);
    await expect(db.query(apply('gold'))).rejects.toThrow(/unknown plan/);
    expect((await db.query('select count(*)::int n from billing_price_history')).rows).toEqual([{ n: 0 }]);
  });
  it('does not touch the on/off switch or the currency', async () => {
    await run(`select public.billing_apply_price('${ID.master}', 'pro', 900, 'price_p') as r`);
    expect((await db.query('select billing_on, currency from billing_settings')).rows).toEqual([{ billing_on: false, currency: 'THB' }]);
  });
});
