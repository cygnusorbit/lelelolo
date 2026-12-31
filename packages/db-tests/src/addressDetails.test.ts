import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let driver: string;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const internal = (sql: string) => su(`select set_config('app.order_internal', '1', false); ${sql}; select set_config('app.order_internal', '', false)`);
const save = (who: string | 'anon', details: string | null, order: string = ID.orderA) => errorOf(db, who, `select public.set_order_address('${order}', ${details === null ? 'null' : `'${details}'`})`);
const read = async (who: string) => (await as<{ details: string }>(db, who, `select details from order_address where order_id = '${ID.orderA}'`)).map((r) => r.details);
const move = (to: string) => internal(`update orders set status = '${to}' where id = '${ID.orderA}'`);

beforeEach(async () => {
  db = await makeDb();
  await internal(`update orders set fulfilment = 'delivery' where id = '${ID.orderA}'`);
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990001', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${token}')`);
});

describe('Address details of a delivery order', () => {
  it('the customer saves, reads, changes and removes their own', async () => {
    expect(await save(ID.custA, '  Tower B, floor 12  ')).toBeNull();
    expect(await read(ID.custA)).toEqual(['Tower B, floor 12']);
    expect(await save(ID.custA, 'Tower C')).toBeNull();
    expect(await read(ID.custA)).toEqual(['Tower C']);
    expect(await save(ID.custA, '   ')).toBeNull();
    expect(await read(ID.custA)).toEqual([]);
  });
  it('nobody else can write them, and nobody can write the table directly', async () => {
    for (const who of [ID.custA2, ID.vendorA, ID.staffA, ID.master]) expect(await save(who, 'x')).toMatch(/order not found/);
    expect(await save('anon', 'x')).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `insert into order_address (order_id, details) values ('${ID.orderA}', 'x')`)).toMatch(/permission denied/);
    await save(ID.custA, 'Tower B');
    expect(await errorOf(db, ID.vendorA, `update order_address set details = 'y'`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, `delete from order_address`)).toMatch(/permission denied/);
  });
  it('the vendor reads them only after accepting, a driver only while assigned, others never', async () => {
    await save(ID.custA, 'Tower B');
    expect(await read(ID.vendorA)).toEqual([]);
    await move('accepted');
    expect(await read(ID.vendorA)).toEqual(['Tower B']);
    expect(await read(driver)).toEqual([]);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', '${driver}')`);
    expect(await read(driver)).toEqual(['Tower B']);
    for (const who of [ID.custA2, ID.vendorA2, ID.vendorB, ID.staffA, ID.master]) expect(await read(who)).toEqual([]);
    expect(await errorOf(db, 'anon', 'select * from order_address')).toMatch(/permission denied/);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', null)`);
    expect(await read(driver)).toEqual([]);
  });
  it('the vendor no longer reads them once the order is cancelled', async () => {
    await save(ID.custA, 'Tower B');
    await move('accepted'); await move('cancelled');
    expect(await read(ID.vendorA)).toEqual([]);
    expect(await read(ID.custA)).toEqual(['Tower B']);
  });
  it('can be changed until the driver is on the way', async () => {
    await move('accepted');
    expect(await save(ID.custA, 'Tower B')).toBeNull();
    await move('on_the_way');
    expect(await save(ID.custA, 'Tower C')).toMatch(/address details can no longer change/);
    expect(await read(ID.custA)).toEqual(['Tower B']);
  });
  it('are only for delivery, and at most 300 letters', async () => {
    expect(await save(ID.custA, 'ก'.repeat(300))).toBeNull();
    expect(await save(ID.custA, 'a'.repeat(301))).toMatch(/address details are too long/);
    for (const way of ['pickup', 'at_my_place']) {
      await internal(`update orders set fulfilment = '${way}' where id = '${ID.orderA}'`);
      expect(await save(ID.custA, 'Tower B')).toMatch(/address details are for delivery orders/);
    }
  });
});
