import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let driver: string;
let other: string;
const newDriver = async (phone: string): Promise<string> => {
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('${phone}', '{"role":"vendor"}'::jsonb) returning id`);
  const id = u.rows[0]!.id;
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, id, `select public.accept_team_invite('${token}')`);
  return id;
};
beforeEach(async () => {
  db = await makeDb();
  driver = await newDriver('0899990006');
  other = await newDriver('0899990007');
  await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
  await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', '${driver}')`);
});

describe('Driver SOS', () => {
  it('the assigned driver can raise an SOS that names the job, and the franchise team sees it', async () => {
    const [a] = await as<{ id: string }>(db, driver, `select public.raise_sos('${ID.orderA}', 13.75, 100.5) as id`);
    expect(await as(db, ID.staffA, `select order_id, user_id from sos_alerts where id = '${a!.id}'`)).toEqual([{ order_id: ID.orderA, user_id: driver }]);
  });
  it('a Team driver who does not hold that job is refused', async () => {
    expect(await errorOf(db, other, `select public.raise_sos('${ID.orderA}', null, null)`)).toContain('order not found');
  });
  it('a driver who left the Team, or was removed, can no longer attach the job', async () => {
    await as(db, driver, 'select public.leave_team()');
    expect(await errorOf(db, driver, `select public.raise_sos('${ID.orderA}', null, null)`)).toContain('order not found');
  });
  it('a driver can still press SOS without an order', async () => {
    const [a] = await as<{ id: string }>(db, other, `select public.raise_sos(null, 13.7, 100.5) as id`);
    expect(a!.id).toBeTruthy();
  });
});
