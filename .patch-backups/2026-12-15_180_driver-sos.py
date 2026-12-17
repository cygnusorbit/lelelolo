"""Phase 40: the Safety button for drivers. Plan: MASTER_PLAN Interface rule (line 98): the Safety Centre has SOS with emergency numbers the Master sets;
Release 1.5 "Vendor's own drivers and team" (a driver works alone in the field). Until now raise_sos refused an order that was not the caller's own customer or vendor order, so an
assigned driver could not attach the job to an SOS. The Safety Centre itself (Account -> Safety Centre) already worked for a driver."""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("180_driver-sos")
src = (ROOT / "supabase/migrations/0022_account_safety_home.sql").read_text()
m = re.search(r"create function public\.raise_sos\(.*?\nend \$\$;", src, re.S)
if m is None:
    p.abort("raise_sos not found in 0022")
body = m.group(0)
OLD = "(customer_id = auth.uid() or vendor_id = auth.uid())"
if body.count(OLD) != 1:
    p.abort("the order check in raise_sos was not found exactly once")
NEW = "(customer_id = auth.uid() or vendor_id = auth.uid() or (assigned_driver = auth.uid() and app.drives(vendor_id, auth.uid())))"
body = body.replace(OLD, NEW).replace("create function", "create or replace function", 1)
p.create("supabase/migrations/0052_driver_sos.sql", "-- 0052: an assigned driver who is still on the vendor's Team can attach that job to an SOS (Phase 40). Everything else in raise_sos is as in 0022.\n" + body + "\n")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0051_team_status.sql'));\n",
               "  await db.exec(migration('0051_team_status.sql'));\n  await db.exec(migration('0052_driver_sos.sql'));\n", done_if="0052_driver_sos")
p.create("packages/db-tests/src/driverSos.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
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
""")
p.replace_once("apps/vendor/app/orders/[id].tsx",
               "      {isDriver ? null : <Safety otherUserId={order.customerId} orderId={order.id} />}\n",
               "      {isDriver\n        ? <Button label={t('safety.openFromOrder')} variant=\"secondary\" onPress={() => router.push({ pathname: '/safety', params: { order: order.id } })} />\n        : <Safety otherUserId={order.customerId} orderId={order.id} />}\n", done_if="{isDriver\n        ? <Button label={t('safety.openFromOrder')}")
p.replace_once("docs/STATUS.md", "- Names (2026-12-15):",
               "- Phase 40 (2026-12-15): the Safety button for drivers (migration 0052, not yet applied to TEST). The driver's order screen opens the Safety Centre with the job named; the SOS reaches the franchise team and the Master as for any user. Report and Block stay vendor and customer only. Not done: SOS from the driver's Home without opening Account.\n- Names (2026-12-15):", done_if="Phase 40 (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 40 (migration 0052): drivers can press SOS from their job; the alert names the job and reaches the franchise team and the Master.\n", done_if="Phase 40 (migration 0052)")
p.apply()
