import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let driver: string;
beforeEach(async () => {
  db = await makeDb();
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990001', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  await db.exec(`update profiles set display_name = 'Noi Driver' where id = '${driver}'; update profiles set display_name = 'Customer Som' where id = '${ID.custA}'`);
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${token}')`);
});

const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); return db.query(sql); };
const status = (who: string, to: string) => errorOf(db, who, `update orders set status = '${to}' where id = '${ID.orderA}' returning id`);
const accept = () => as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
const assign = (who: string, order: string, to: string | null) => errorOf(db, who, `select public.assign_order('${order}', ${to === null ? 'null' : `'${to}'`})`);
const mine = async (who: string) => (await as<{ id: string }>(db, who, 'select id from orders')).map((r) => r.id);

describe('Assign: who may assign what', () => {
  it('only the vendor of an accepted order, only to a Team member, or to nobody', async () => {
    expect(await assign(ID.vendorA, ID.orderA, driver)).toContain('after you accept it');
    await accept();
    expect(await assign(ID.custA, ID.orderA, driver)).toContain('order not found');
    expect(await assign(ID.vendorA2, ID.orderA, driver)).toContain('order not found');
    expect(await assign(driver, ID.orderA, driver)).toContain('order not found');
    expect(await assign(ID.vendorA, ID.orderA, ID.custA)).toContain('not on your Team');
    expect(await assign(ID.vendorA, ID.orderA, driver)).toBeNull();
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: driver });
    expect(await assign(ID.vendorA, ID.orderA, null)).toBeNull();
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: null });
  });
  it('cannot be assigned any other way', async () => {
    await accept();
    expect(await errorOf(db, ID.vendorA, `update orders set assigned_driver = '${driver}' where id = '${ID.orderA}'`)).toContain('Assign only');
    expect(await errorOf(db, ID.custA, `update orders set assigned_driver = '${driver}' where id = '${ID.orderA}'`)).not.toBeNull();
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await errorOf(db, driver, `update orders set assigned_driver = null where id = '${ID.orderA}'`)).toContain('Assign only');
  });
});

describe('Driver mode: what a driver sees and does', () => {
  it('sees nothing until assigned, then only that order with its items and exact location', async () => {
    await accept();
    expect(await mine(driver)).toEqual([]);
    expect(await as(db, driver, 'select * from order_private_location')).toHaveLength(0);
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await mine(driver)).toEqual([ID.orderA]);
    expect(await as(db, driver, 'select * from order_private_location')).toHaveLength(1);
    expect((await as(db, driver, 'select id from order_items')).length).toBe((await su(`select id from order_items where order_id = '${ID.orderA}'`)).rows.length);
    expect(await as(db, driver, 'select * from conversations')).toHaveLength(0);
  });
  it('does the whole job: on my way, live pin, arrive, start, proof photo, done, completion code', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await status(driver, 'on_the_way')).toBeNull();
    expect(await errorOf(db, driver, `update vendor_live_location set lat = 13.71 where order_id = '${ID.orderA}'`)).toBeNull();
    expect(await status(driver, 'arrived')).toBeNull();
    expect(await status(driver, 'started')).toBeNull();
    expect(await status(driver, 'done')).toContain('proof photo');
    expect(await errorOf(db, driver, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p.jpg', 13.7, 100.5)`)).toBeNull();
    expect(await as(db, ID.custA, 'select path from order_photos')).toHaveLength(1);
    expect(await status(driver, 'done')).toBeNull();
    expect(await errorOf(db, driver, `select public.confirm_completion('${ID.orderA}', 'wrong')`)).toContain('wrong code');
    const code = (await su(`select code from order_completion_codes where order_id = '${ID.orderA}'`)).rows[0] as { code: string };
    expect(await errorOf(db, driver, `select public.confirm_completion('${ID.orderA}', '${code.code}')`)).toBeNull();
    expect((await su(`select completion_method from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ completion_method: 'code' });
  });
  it('cannot cancel, change the price, mark paid, propose extras, or touch another vendor\'s order', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    expect(await status(driver, 'cancelled')).toContain('only move a job forward');
    expect(await errorOf(db, driver, `update orders set locked_price_minor = 1 where id = '${ID.orderA}'`)).not.toBeNull();
    await status(driver, 'on_the_way'); await status(driver, 'arrived'); await status(driver, 'started');
    expect(await errorOf(db, driver, `select public.mark_paid('${ID.orderA}')`)).toContain('not allowed');
    expect(await errorOf(db, driver, `insert into order_extras (order_id, description, amount_minor) values ('${ID.orderA}', 'x', 100)`)).not.toBeNull();
    expect(await errorOf(db, driver, `update orders set status = 'done' where id = '${ID.orderB}'`)).toBeNull(); // updates no rows: not visible to the driver
    expect((await su(`select status from orders where id = '${ID.orderB}'`)).rows[0]).not.toEqual({ status: 'done' });
  });
  it('another driver on the same Team does not see the order', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990002', '{"role":"vendor"}'::jsonb) returning id`);
    const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
    await as(db, u.rows[0]!.id, `select public.accept_team_invite('${token}')`);
    expect(await mine(u.rows[0]!.id)).toEqual([]);
  });
});

describe('Who sees whom', () => {
  it('the customer and vendor see the driver; the driver sees the customer name; strangers see nothing', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    const people = async (who: string) => (await as<{ r: { driver: { name: string } | null; customer: { name: string } | null } }>(db, who, `select public.order_people('${ID.orderA}') as r`))[0]!.r;
    expect(await people(ID.custA)).toEqual({ driver: { id: driver, name: 'Noi Driver' }, customer: null });
    expect(await people(ID.vendorA)).toEqual({ driver: { id: driver, name: 'Noi Driver' }, customer: null });
    expect(await people(driver)).toEqual({ driver: { id: driver, name: 'Noi Driver' }, customer: { name: 'Customer Som' } });
    expect(await errorOf(db, ID.custA2, `select public.order_people('${ID.orderA}')`)).toContain('order not found');
    expect(await errorOf(db, ID.vendorB, `select public.order_people('${ID.orderA}')`)).toContain('order not found');
  });
});

describe('Leaving or removal', () => {
  it('frees open orders at once and ends the driver\'s view; done orders keep the name for the history', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    await as(db, ID.vendorA, `select public.remove_team_member('${driver}')`);
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: null });
    expect(await mine(driver)).toEqual([]);
  });
  it('a finished order stays assigned but the driver who left cannot read it', async () => {
    await accept();
    await assign(ID.vendorA, ID.orderA, driver);
    for (const to of ['on_the_way', 'arrived', 'started']) await status(driver, to);
    await as(db, driver, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p.jpg', 13.7, 100.5)`);
    expect(await status(driver, 'done')).toBeNull();
    await as(db, driver, 'select public.leave_team()');
    expect((await su(`select assigned_driver from orders where id = '${ID.orderA}'`)).rows[0]).toEqual({ assigned_driver: driver });
    expect(await mine(driver)).toEqual([]);
  });
});
