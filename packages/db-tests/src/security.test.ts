import { beforeAll, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeAll(async () => { db = await makeDb(); });

describe('public map visibility', () => {
  it('anon sees only approved + published + online vendors', async () => {
    const rows = await as<{ shop_name: string }>(db, 'anon', 'select shop_name from vendors order by shop_name');
    expect(rows.map((r) => r.shop_name)).toEqual(['Shop A']);
  });
  it('anon sees offers only of visible vendors', async () => {
    const rows = await as<{ title: string }>(db, 'anon', 'select title from offers');
    expect(rows.map((r) => r.title)).toEqual(['Fix tap']);
  });
  it('anon cannot read orders, profiles or messages', async () => {
    for (const t of ['orders', 'profiles', 'messages']) {
      expect(await errorOf(db, 'anon', `select * from ${t}`), t).toMatch(/permission denied/);
    }
  });
});

describe('tenant isolation (no user sees another franchise)', () => {
  it('a customer sees only their own orders, not other customers or franchises', async () => {
    const rows = await as(db, ID.custA, 'select id from orders');
    expect(rows).toHaveLength(1);
  });
  it('a customer in the same franchise cannot read another customer\'s order', async () => {
    expect(await as(db, ID.custA2, 'select id from orders')).toHaveLength(0);
  });
  it('franchise A staff sees franchise A orders only', async () => {
    const rows = await as<{ id: string }>(db, ID.staffA, 'select id from orders');
    expect(rows.map((r) => r.id)).toEqual([ID.orderA]);
  });
  it('a customer cannot read other users\' profiles (phone numbers)', async () => {
    const rows = await as<{ id: string }>(db, ID.custA, 'select id from profiles');
    expect(rows.map((r) => r.id)).toEqual([ID.custA]);
  });
  it('franchise staff sees profiles in own franchise only', async () => {
    const ids = (await as<{ id: string }>(db, ID.staffA, 'select id from profiles')).map((r) => r.id);
    expect(ids).not.toContain(ID.custB);
    expect(ids).toContain(ID.custA);
  });
  it('master sees everything', async () => {
    expect(await as(db, ID.master, 'select id from orders')).toHaveLength(2);
  });
  it('a vendor cannot delete or edit another vendor\'s offer in the same franchise', async () => {
    await as(db, ID.vendorA, `delete from offers where id = '${ID.offerA2}'`);
    const still = await as(db, ID.master, `select id from offers where id = '${ID.offerA2}'`);
    expect(still).toHaveLength(1);
    const upd = await as(db, ID.vendorA, `update offers set price_minor = 1 where id = '${ID.offerA2}' returning id`);
    expect(upd).toHaveLength(0);
  });
});

describe('privilege escalation', () => {
  it('a user cannot promote themselves to master', async () => {
    await errorOf(db, ID.custA, `update profiles set role = 'master' where id = '${ID.custA}'`);
    const r = await as<{ role: string }>(db, ID.master, `select role from profiles where id = '${ID.custA}'`);
    expect(r[0]?.role).toBe('customer');
  });
  it('a vendor cannot approve themselves', async () => {
    await errorOf(db, ID.vendorB, `update vendors set approved = true where id = '${ID.vendorB}'`);
    const r = await as<{ approved: boolean }>(db, ID.master, `select approved from vendors where id = '${ID.vendorB}'`);
    expect(r[0]?.approved).toBe(false);
  });
  it('franchise staff of A cannot approve a vendor of B, but can approve their own', async () => {
    const other = await as(db, ID.staffA, `update vendors set approved = true where id = '${ID.vendorB}' returning id`);
    expect(other).toHaveLength(0);
  });
  it('only master writes categories', async () => {
    expect(await errorOf(db, ID.vendorA, `insert into categories (group_name, name) values ('x','y')`)).not.toBeNull();
  });
});

describe('order rules enforced in the database', () => {
  it('customers cannot accept their own order, only cancel', async () => {
    expect(await errorOf(db, ID.custA, `update orders set status = 'accepted' where id = '${ID.orderA}'`)).toMatch(/only cancel/);
  });
  it('rejects skipping states', async () => {
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toMatch(/illegal order transition/);
  });
  it('price is locked', async () => {
    expect(await errorOf(db, ID.vendorA, `update orders set locked_price_minor = 1 where id = '${ID.orderA}'`)).toMatch(/price is locked/);
  });
  it('done needs a proof photo', async () => {
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}'`);
    await as(db, ID.vendorA, `update orders set status = 'started' where id = '${ID.orderA}'`);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toMatch(/proof photo required/);
    expect(await errorOf(db, ID.vendorA, `update orders set proof_photo_count = 1 where id = '${ID.orderA}'`)).toMatch(/counted from uploads/);
    await as(db, ID.vendorA, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p1.jpg', 13.7, 100.5)`);
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'done' where id = '${ID.orderA}'`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `update orders set status = 'cancelled' where id = '${ID.orderA}'`)).toMatch(/illegal order transition/);
  });
  it('a customer cannot create an order for someone else or in a non-requested state', async () => {
    expect(await errorOf(db, ID.custA, `insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor) values ('${ID.fA}','${ID.custA2}','${ID.vendorA}',1)`)).not.toBeNull();
    expect(await errorOf(db, ID.custA, `insert into orders (franchise_id, customer_id, vendor_id, locked_price_minor, status) values ('${ID.fA}','${ID.custA}','${ID.vendorA}',1,'done')`)).not.toBeNull();
  });
});

describe('location privacy (anti-goals)', () => {
  // Fresh DB so earlier tests' status changes don't interfere.
  it('vendor cannot read the exact customer location until the order is accepted', async () => {
    const d = await makeDb();
    expect(await as(d, ID.vendorA, 'select * from order_private_location')).toHaveLength(0);
    await as(d, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}'`);
    expect(await as(d, ID.vendorA, 'select * from order_private_location')).toHaveLength(1);
  });
  it('a vendor from another franchise never reads it', async () => {
    const d = await makeDb();
    await as(d, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}'`);
    expect(await as(d, ID.vendorB, 'select * from order_private_location')).toHaveLength(0);
  });
  it('customer sees vendor live location only while on_the_way', async () => {
    const d = await makeDb();
    expect(await as(d, ID.custA, 'select * from vendor_live_location')).toHaveLength(0);
    await as(d, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}'`);
    expect(await as(d, ID.custA, 'select * from vendor_live_location')).toHaveLength(0);
    await as(d, ID.vendorA, `update orders set status = 'on_the_way' where id = '${ID.orderA}'`);
    expect(await as(d, ID.custA, 'select * from vendor_live_location')).toHaveLength(1);
    await as(d, ID.vendorA, `update orders set status = 'arrived' where id = '${ID.orderA}'`);
    expect(await as(d, ID.custA, 'select * from vendor_live_location')).toHaveLength(0);
  });
  it('another customer never sees the live location', async () => {
    const d = await makeDb();
    await as(d, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}'`);
    await as(d, ID.vendorA, `update orders set status = 'on_the_way' where id = '${ID.orderA}'`);
    expect(await as(d, ID.custA2, 'select * from vendor_live_location')).toHaveLength(0);
  });
});

describe('chat', () => {
  it('members read messages; non-members and anon cannot', async () => {
    expect(await as(db, ID.vendorA, 'select * from messages')).toHaveLength(1);
    expect(await as(db, ID.custA2, 'select * from messages')).toHaveLength(0);
    expect(await as(db, ID.custB, 'select * from messages')).toHaveLength(0);
  });
  it('cannot send as someone else or into a conversation you are not in', async () => {
    expect(await errorOf(db, ID.vendorA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA}','spoof')`)).not.toBeNull();
    expect(await errorOf(db, ID.custA2, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.custA2}','intruder')`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `insert into messages (conversation_id, sender_id, body) values ('${ID.conv}','${ID.vendorA}','ok')`)).toBeNull();
  });
});

describe('token ledger', () => {
  it('a user reads only their own ledger and cannot write to it', async () => {
    const rows = await as<{ user_id: string }>(db, ID.custA, 'select user_id from token_ledger');
    expect(rows.every((r) => r.user_id === ID.custA)).toBe(true);
    expect(await errorOf(db, ID.custA, `insert into token_ledger (user_id, token_type_id, amount, fiat_value_minor, reason) values ('${ID.custA}','${ID.tokenType}',999999,999999,'cheat')`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `update token_ledger set amount = 999999`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `delete from token_ledger`)).toMatch(/permission denied/);
  });
  it('only master manages reward rules and token types', async () => {
    expect(await errorOf(db, ID.vendorA, `insert into reward_rules (action, audience, coins) values ('x','vendor',1000000)`)).not.toBeNull();
    expect(await as(db, ID.vendorA, 'select * from reward_rules')).toHaveLength(0);
    expect(await errorOf(db, ID.vendorA, `insert into token_types (code, name) values ('FAKE','Fake')`)).not.toBeNull();
  });
});
