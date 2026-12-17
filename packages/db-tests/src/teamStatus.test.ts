import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
let driver: string;
type Member = { driver_id: string; open_jobs: number; done_jobs: number };
const members = async () => (await as<{ t: { members: Member[] } }>(db, ID.vendorA, 'select public.my_team() as t'))[0]!.t.members;
beforeEach(async () => {
  db = await makeDb();
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990005', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  const token = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${token}')`);
});

describe('Team busy/free and finished jobs', () => {
  it('starts free with nothing finished, turns busy on assignment, and counts the job as finished when it is done', async () => {
    expect(await members()).toEqual([{ driver_id: driver, name: null, phone: expect.any(String), joined_at: expect.any(String), open_jobs: 0, done_jobs: 0 }]);
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', '${driver}')`);
    expect(await members()).toEqual([expect.objectContaining({ open_jobs: 1, done_jobs: 0 })]);
    for (const to of ['on_the_way', 'arrived', 'started']) await as(db, driver, `update orders set status = '${to}' where id = '${ID.orderA}' returning id`);
    await as(db, driver, `select public.add_order_photo('${ID.orderA}', 'proof', '${ID.orderA}/p.jpg', 13.7, 100.5)`);
    await as(db, driver, `update orders set status = 'done' where id = '${ID.orderA}' returning id`);
    expect(await members()).toEqual([expect.objectContaining({ open_jobs: 0, done_jobs: 1 })]);
  });
  it('is free again when the shop takes the job back', async () => {
    await as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', '${driver}')`);
    await as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', null)`);
    expect(await members()).toEqual([expect.objectContaining({ open_jobs: 0, done_jobs: 0 })]);
  });
});
