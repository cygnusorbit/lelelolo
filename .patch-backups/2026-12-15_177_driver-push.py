"""Phase 38: push notifications for drivers. Plan: MASTER_PLAN Release 1.5 "Vendor's own drivers and team" (line 236) and line 176 (status updates with push).
A driver is told when the shop assigns a job (and when a job is taken off them); the vendor is told when a driver joins the Team. Same outbox and language rule as 0009/0011:
no names, prices or addresses in the text."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("177_driver-push")
p.create("supabase/migrations/0050_driver_push.sql", r"""-- 0050: push for drivers (Phase 38).
-- A driver hears about a new job (the order opens when the notification is tapped, as for any order news). A driver who is still on the Team and loses a job hears that too.
-- When a driver leaves or is removed, the jobs are freed by app.free_driver_orders after the Team row is gone, so that person gets nothing.
create function app.push_on_assignment() returns trigger language plpgsql security definer set search_path = public as $$
declare d jsonb := jsonb_build_object('orderId', new.id);
begin
  if new.assigned_driver is not distinct from old.assigned_driver then return null; end if;
  if old.assigned_driver is not null and exists (select 1 from team_members m where m.vendor_id = new.vendor_id and m.driver_id = old.assigned_driver) then
    perform app.queue_push(old.assigned_driver, 'A job was taken off you', 'The shop gave it to someone else.', 'งานถูกย้ายออกจากคุณ', 'ร้านมอบหมายให้คนอื่น', d);
  end if;
  if new.assigned_driver is not null then
    perform app.queue_push(new.assigned_driver, 'New job', 'The shop assigned you a job. Open the app to see it.', 'มีงานใหม่', 'ร้านมอบหมายงานให้คุณ เปิดแอปเพื่อดูงาน', d);
  end if;
  return null;
end $$;
create trigger orders_push_assignment after update of assigned_driver on orders for each row execute function app.push_on_assignment();

-- The vendor hears that a driver accepted the invitation. The tap opens the Team screen (data.screen = 'team').
create function app.push_on_team_join() returns trigger language plpgsql security definer set search_path = public as $$
begin
  perform app.queue_push(new.vendor_id, 'A driver joined your Team', 'Open Team to assign jobs.', 'มีคนขับเข้าร่วมทีมของคุณ', 'เปิดทีมเพื่อมอบหมายงาน', jsonb_build_object('screen', 'team'));
  return null;
end $$;
create trigger team_members_push_join after insert on team_members for each row execute function app.push_on_team_join();

revoke all on function app.push_on_assignment(), app.push_on_team_join() from public, anon, authenticated;
""")
p.replace_once("packages/db-tests/src/harness.ts",
               "  await db.exec(migration('0049_admin_drivers.sql'));\n",
               "  await db.exec(migration('0049_admin_drivers.sql'));\n  await db.exec(migration('0050_driver_push.sql'));\n", done_if="0050_driver_push")
p.create("packages/db-tests/src/driverPush.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, makeDb } from './harness';

let db: PGlite;
let driver: string;
type Out = { title: string; title_th: string; body: string; data: Record<string, unknown> };
const outbox = async (user: string) => (await db.query<Out>(`select title, title_th, body, data from push_outbox where user_id = '${user}' order by created_at, title`)).rows;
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
    expect(await outbox(ID.vendorA)).toEqual([expect.objectContaining({ title: 'A driver joined your Team', data: { screen: 'team' } })]);
    expect((await outbox(ID.vendorA))[0]!.title_th).toBe('มีคนขับเข้าร่วมทีมของคุณ');
  });
  it('tells the driver about a job, opening that order, and about a job taken off them', async () => {
    await join();
    await accept();
    await assign(driver);
    expect(await outbox(driver)).toEqual([expect.objectContaining({ title: 'New job', data: { orderId: ID.orderA } })]);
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
""")
# ---- tap: the Team-joined notification opens the vendor app's Team screen
p.replace_once("packages/supabase/src/pushTap.ts",
               "  const request = idOf(d['requestId']);\n  if (!request) return null;\n",
               "  if (d['screen'] === 'team' && app === 'vendor') return '/team'; // \"a driver joined your Team\"\n  const request = idOf(d['requestId']);\n  if (!request) return null;\n", done_if="'/team'")
p.replace_once("packages/supabase/src/pushTap.test.ts",
               "    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();\n",
               "    expect(notificationTarget('vendor', { requestId: 'x; drop table' })).toBeNull();\n    expect(notificationTarget('vendor', { screen: 'team' })).toBe('/team');\n    expect(notificationTarget('customer', { screen: 'team' })).toBeNull();\n    expect(notificationTarget('vendor', { screen: '../x' })).toBeNull();\n", done_if="screen: 'team'")
# ---- docs
p.replace_once("docs/STATUS.md", "- Phase 33 (2026-12-15):",
               "- Phase 38 (2026-12-15): push for drivers (migration 0050, not yet applied to TEST): the driver is told about a new job (tap opens the order) and about a job taken off them; the vendor is told when a driver joins (tap opens Team). Texts in English and Thai, no names or addresses. Not done: a push to the customer when a driver is assigned (the order screen already shows the driver), a push when a driver finishes (the customer already gets Work is done).\n- Phase 33 (2026-12-15):", done_if="Phase 38 (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 38 (migration 0050): push notifications for drivers. A driver hears about a new job and about a job taken off them; the vendor hears when a driver joins the Team.\n", done_if="Phase 38 (migration 0050)")
p.apply()
