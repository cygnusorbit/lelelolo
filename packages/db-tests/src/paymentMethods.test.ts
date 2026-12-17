import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

const CAT_PLUMB = '00000000-0000-4000-8000-000000000101'; // instant request
let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const enabled = async (who: string | 'anon' = ID.custA) => (await as<{ m: string[] }>(db, who, 'select public.enabled_payment_methods()::text[] as m'))[0]!.m;
const request = (payment: string) => `select public.create_request('${CAT_PLUMB}', 'Leaking tap', 50000, '${payment}', 13.7563, 100.5018)`;

describe('payment methods switch', () => {
  it('starts with cash only, and anyone may read which methods are on', async () => {
    expect(await enabled()).toEqual(['cash']);
    expect(await enabled('anon')).toEqual(['cash']);
    expect(await errorOf(db, ID.custA, 'select * from payment_method_settings')).toMatch(/permission denied/);
  });

  it('only the Master changes it, and at least one method stays on', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_payment_method_enabled('promptpay', true)`)).toContain('only the Master');
    expect(await errorOf(db, ID.staffA, `select public.set_payment_method_enabled('promptpay', true)`)).toContain('only the Master');
    expect(await errorOf(db, 'anon', `select public.set_payment_method_enabled('promptpay', true)`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('cash', false)`)).toContain('at least one');
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('promptpay', null)`)).toContain('on or off');
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('promptpay', true)`)).toBeNull();
    expect(await enabled()).toEqual(['cash', 'promptpay']);
    expect(await errorOf(db, ID.master, `select public.set_payment_method_enabled('cash', false)`)).toBeNull();
    expect(await enabled()).toEqual(['promptpay']);
  });

  it('refuses a new request with a method that is off, and accepts it once the Master switches it on', async () => {
    await db.exec(`update vendors set category_id = '${CAT_PLUMB}'`);
    expect(await errorOf(db, ID.custA, request('promptpay'))).toContain('not available');
    expect(await errorOf(db, ID.custA, request('bank_transfer'))).toContain('not available');
    expect(await errorOf(db, ID.custA, request('cash'))).toBeNull();
    await as(db, ID.master, `select public.set_payment_method_enabled('promptpay', true)`);
    expect(await errorOf(db, ID.custA2, request('promptpay'))).toBeNull();
  });

  it('refuses a new order with a method that is off', async () => {
    const insert = (payment: string) => `insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, payment_method)
      values ('${ID.fA}', '${ID.custA}', '${ID.vendorA}', 100, '${payment}')`;
    await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`);
    await expect(db.exec(insert('bank_transfer'))).rejects.toThrow(/not available/);
    await expect(db.exec(insert('cash'))).resolves.not.toThrow();
  });

  it('leaves an order that already exists alone when its method is switched off later', async () => {
    await as(db, ID.master, `select public.set_payment_method_enabled('promptpay', true)`);
    await db.exec(`update orders set payment_method = 'promptpay' where id = '${ID.orderA}'`);
    await as(db, ID.master, `select public.set_payment_method_enabled('promptpay', false)`);
    expect((await db.query<{ p: string }>(`select payment_method p from orders where id = '${ID.orderA}'`)).rows[0]!.p).toBe('promptpay');
  });
});
