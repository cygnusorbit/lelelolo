import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const signUp = async (meta: string): Promise<{ role: string; franchise_id: string | null; phone: string | null }> => {
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('+66800000001', '${meta}'::jsonb) returning id`);
  const p = await db.query<{ role: string; franchise_id: string | null; phone: string | null }>(`select role, franchise_id, phone from profiles where id = '${u.rows[0]?.id}'`);
  return p.rows[0] ?? { role: 'missing', franchise_id: null, phone: null };
};

describe('automatic profile on sign-up', () => {
  it('creates a customer profile in the launch franchise with the phone number', async () => {
    const p = await signUp('{}');
    expect(p).toEqual({ role: 'customer', franchise_id: ID.fA, phone: '+66800000001' });
  });
  it('lets a person sign up as a vendor', async () => {
    expect((await signUp('{"role":"vendor"}')).role).toBe('vendor');
  });
  it('never lets sign-up data create a master, franchise or driver account', async () => {
    for (const role of ['master', 'franchise', 'driver', 'affiliate', '']) {
      expect((await signUp(`{"role":"${role}"}`)).role, role).toBe('customer');
    }
  });
  it('still creates the profile when no franchise exists yet', async () => {
    await db.exec('update franchises set is_master = true');
    expect((await signUp('{}')).franchise_id).toBeNull();
  });
});

describe('tenant isolation cannot be changed by the user', () => {
  it('a customer cannot move themselves into another franchise', async () => {
    await errorOf(db, ID.custA, `update profiles set franchise_id = '${ID.fB}' where id = '${ID.custA}'`);
    const r = await as<{ franchise_id: string }>(db, ID.master, `select franchise_id from profiles where id = '${ID.custA}'`);
    expect(r[0]?.franchise_id).toBe(ID.fA);
  });
  it('a customer edits their own name through update_my_profile (direct writes are closed since 0022)', async () => {
    expect(await errorOf(db, ID.custA, `select public.update_my_profile('New name', null, null)`)).toBeNull();
    const r = await as<{ display_name: string }>(db, ID.master, `select display_name from profiles where id = '${ID.custA}'`);
    expect(r[0]?.display_name).toBe('New name');
  });
  it('a provider cannot move their shop into another franchise or forge an offer for it', async () => {
    expect(await errorOf(db, ID.vendorA, `update vendors set franchise_id = '${ID.fB}' where id = '${ID.vendorA}'`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fB}','${ID.vendorA}','${ID.cat}','Forged',1)`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into offers (franchise_id, vendor_id, category_id, title, price_minor) values ('${ID.fA}','${ID.vendorA}','${ID.cat}','Genuine',1)`)).toBeNull();
  });
  it('a provider can still edit their own shop details', async () => {
    expect(await as(db, ID.vendorA, `update vendors set shop_name = 'Renamed' where id = '${ID.vendorA}' returning id`)).toHaveLength(1);
  });
});

describe('extra charge insert without a franchise id (as the app sends it)', () => {
  it('fills the franchise from the order', async () => {
    const o = await as<{ id: string }>(db, ID.custA, `select public.place_order('${ID.vendorA}', '[{"offer_id":"${ID.offerA}","quantity":1}]'::jsonb, null, 'cash') as id`);
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${o[0]?.id}'`);
    const x = await as<{ franchise_id: string; status: string }>(db, ID.vendorA, `insert into order_extras (order_id, description, amount_minor) values ('${o[0]?.id}','Pipe',500) returning franchise_id, status`);
    expect(x[0]).toEqual({ franchise_id: ID.fA, status: 'proposed' });
  });
});
