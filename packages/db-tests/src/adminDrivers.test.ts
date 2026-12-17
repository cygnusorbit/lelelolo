import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let driver: string;
type Row = { driver_id: string; name: string | null; shop_name: string; jobs_active: number; jobs_done: number };
const list = async () => (await as<{ r: Row[] }>(db, ID.master, 'select public.admin_drivers() as r'))[0]!.r;
beforeEach(async () => {
  db = await makeDb();
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990003', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  await db.exec(`update profiles set display_name = 'Noi Driver' where id = '${driver}'`);
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${token}')`);
});

describe('Master Drivers list', () => {
  it('is empty of drivers who left, and only the Master may read it', async () => {
    expect(await list()).toHaveLength(1);
    for (const who of [ID.vendorA, ID.staffA, ID.custA, driver]) expect(await errorOf(db, who, 'select public.admin_drivers()')).toContain('only the Master');
    expect(await errorOf(db, 'anon', 'select public.admin_drivers()')).not.toBeNull();
    await as(db, driver, 'select public.leave_team()');
    expect(await list()).toHaveLength(0);
  });
  it('shows the driver, the vendor and the job counts', async () => {
    const shop = (await db.query<{ shop_name: string }>(`select shop_name from vendors where id = '${ID.vendorA}'`)).rows[0]!.shop_name;
    expect((await list())[0]).toMatchObject({ driver_id: driver, name: 'Noi Driver', shop_name: shop, jobs_active: 0, jobs_done: 0 });
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', '${driver}')`);
    expect((await list())[0]).toMatchObject({ jobs_active: 1, jobs_done: 0 });
    for (const to of ['on_the_way', 'arrived', 'started']) await as(db, driver, `update orders set status = '${to}' where id = '${ID.orderA}' returning id`);
    await as(db, driver, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p.jpg', 13.7, 100.5)`);
    await as(db, driver, `update orders set status = 'done' where id = '${ID.orderA}' returning id`);
    expect((await list())[0]).toMatchObject({ jobs_active: 0, jobs_done: 1 });
  });
});
