import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
let driver: string;
type Out = { title: string; title_th: string; body: string; data: Record<string, unknown> };
const outbox = async (user: string) => (await db.query<Out>(`select title, (select r.title from app.render_message(data->>'messageKey', 'th', coalesce(data->'messageParams', '{}'::jsonb)) r) as title_th, body, data from push_outbox where user_id = '${user}' order by created_at, title`)).rows;
const token = (user: string, name: string) => db.exec(`insert into device_push_tokens (user_id, token, platform, app) values ('${user}', 'ExponentPushToken[${name}]', 'ios', 'vendor')`);

beforeEach(async () => {
  db = await makeDb();
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('0899990004', '{"role":"vendor"}'::jsonb) returning id`);
  driver = u.rows[0]!.id;
  await token(ID.vendorA, 'vendor');
  await token(driver, 'driver');
});
const join = async () => {
  const t = (await as<{ t: string }>(db, ID.vendorA, 'select public.create_team_invite() as t'))[0]!.t;
  await as(db, driver, `select public.accept_team_invite('${t}')`);
};
const accept = () => as(db, ID.vendorA, `update orders set status = 'accepted' where id = '${ID.orderA}' returning id`);
const assign = (to: string | null) => as(db, ID.vendorA, `select public.assign_order('${ID.orderA}', ${to === null ? 'null' : `'${to}'`})`);

describe('Driver push', () => {
  it('tells the vendor when a driver joins, and opens the Team screen', async () => {
    await join();
    expect(await outbox(ID.vendorA)).toEqual([expect.objectContaining({ title: 'A driver joined your Team', data: { screen: 'team', messageKey: 'team.driver_joined', messageParams: {} } })]);
    expect((await outbox(ID.vendorA))[0]!.title_th).toBe('มีคนขับเข้าร่วมทีมของคุณ');
  });
  it('tells the driver about a job, opening that order, and about a job taken off them', async () => {
    await join();
    await accept();
    await assign(driver);
    expect(await outbox(driver)).toEqual([expect.objectContaining({ title: 'New job', data: { orderId: ID.orderA, messageKey: 'job.new', messageParams: {} } })]);
    await assign(null);
    expect((await outbox(driver)).map((o) => o.title)).toEqual(['New job', 'A job was taken off you']);
  });
  it('says nothing when the assignment does not change, and carries no name or address', async () => {
    await join();
    await accept();
    await assign(driver);
    await assign(driver);
    const sent = await outbox(driver);
    expect(sent).toHaveLength(1);
    expect(JSON.stringify(sent)).not.toMatch(/Noi|Bangkok|baht/i);
  });
  it('sends nothing to a driver who left the Team (their jobs are freed after they are gone)', async () => {
    await join();
    await accept();
    await assign(driver);
    await as(db, driver, 'select public.leave_team()');
    expect((await outbox(driver)).map((o) => o.title)).toEqual(['New job']);
  });
});
