"""Phase 37: the Master Drivers page (website, read only) and migration 0049. Plan: MASTER_PLAN Names table, "Pages named after the role" (Drivers), and Release 1.5
"Vendor's own drivers and team" (line 236). The Master reads every driver on every vendor's Team; vendors invite and remove their own drivers."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("175_master-drivers-page")
p.create("supabase/migrations/0049_admin_drivers.sql", r"""-- 0049: the Master's Drivers list (Phase 37). Read only. Master only: nobody else gets a list of drivers across vendors.
create function public.admin_drivers() returns jsonb
language plpgsql stable security definer set search_path = public as $$
begin
  if not app.is_master() then raise exception 'only the Master can list drivers'; end if;
  return coalesce((
    select jsonb_agg(jsonb_build_object(
      'driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone, 'franchise_id', p.franchise_id,
      'vendor_id', m.vendor_id, 'shop_name', v.shop_name, 'joined_at', m.joined_at,
      'jobs_active', (select count(*) from orders o where o.assigned_driver = m.driver_id and o.vendor_id = m.vendor_id and o.status not in ('done', 'cancelled')),
      'jobs_done', (select count(*) from orders o where o.assigned_driver = m.driver_id and o.vendor_id = m.vendor_id and o.status = 'done')
    ) order by m.joined_at desc)
    from team_members m join profiles p on p.id = m.driver_id join vendors v on v.id = m.vendor_id
  ), '[]'::jsonb);
end $$;
revoke all on function public.admin_drivers() from public, anon;
grant execute on function public.admin_drivers() to authenticated;
""")
p.replace_once("packages/db-tests/src/harness.ts",
               "  await db.exec(migration('0048_assign_orders.sql'));\n",
               "  await db.exec(migration('0048_assign_orders.sql'));\n  await db.exec(migration('0049_admin_drivers.sql'));\n", done_if="0049_admin_drivers")
p.create("packages/db-tests/src/adminDrivers.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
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
""")
p.create("apps/web/src/components/DriverList.tsx", r"""'use client';
import { useState } from 'react';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Card, Field, Muted, Notice, Row, Select, Table } from './ui';

type DriverRow = {
  driver_id: string; name: string | null; phone: string | null; franchise_id: string | null; vendor_id: string; shop_name: string;
  joined_at: string; jobs_active: number; jobs_done: number;
};
type Named = { id: string; name: string };
const ALL = '';

/** Every driver on any vendor's Team, for the Master (read only: vendors invite and remove their own drivers). The database function admin_drivers answers the Master only. */
export const DriverList = () => {
  const client = getClient();
  const [search, setSearch] = useState('');
  const [franchise, setFranchise] = useState<string>(ALL);
  const drivers = useLoad<DriverRow[]>(async () => (client ? client.rpc('admin_drivers') : { data: null, error: { message: 'not connected' } }));
  const franchises = useLoad<Named[]>(async () => (client ? client.from('franchises').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }));
  const all = drivers.data ?? [];
  const needle = search.trim().toLowerCase();
  const rows = all.filter((d) => (franchise === ALL || d.franchise_id === franchise)
    && (needle === '' || (d.name ?? '').toLowerCase().includes(needle) || (d.phone ?? '').includes(needle) || d.shop_name.toLowerCase().includes(needle)));
  const nameOf = (id: string | null) => franchises.data?.find((f) => f.id === id)?.name ?? '—';

  return (
    <Card title="Drivers">
      <Muted>Drivers who joined a vendor's Team. Each driver works for one vendor and sees only the jobs that vendor assigns. Vendors invite and remove their own drivers.</Muted>
      <Row>
        <Field label="Search by name, phone or vendor" value={search} onChange={setSearch} maxLength={80} />
        <Select label="Franchise" value={franchise} onChange={setFranchise} options={[{ value: ALL, label: 'All' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      </Row>
      {drivers.error ? <Notice kind="error">{drivers.error}</Notice> : null}
      <Muted>{drivers.loading ? 'Loading…' : `Showing ${rows.length} of ${all.length} drivers`}</Muted>
      <Table
        head={['Name', 'Phone', 'Vendor', 'Franchise', 'Joined', 'Open jobs', 'Finished jobs']}
        empty="No drivers match."
        loading={drivers.loading}
        rows={rows.map((d) => [d.name?.trim() || '(no name)', d.phone ?? '—', d.shop_name.trim() || '(no shop name)', nameOf(d.franchise_id), new Date(d.joined_at).toLocaleDateString('en-GB'), d.jobs_active, d.jobs_done])}
      />
    </Card>
  );
};
""")
p.create("apps/web/src/app/admin/drivers/page.tsx", r"""'use client';
import { Shell } from '../../../components/Shell';
import { DriverList } from '../../../components/DriverList';

export default function Drivers() {
  return <Shell area="master" title="Drivers"><DriverList /></Shell>;
}
""")
p.replace_once("apps/web/src/lib/nav.ts",
               "  { href: '/admin/customers', label: 'Customers', area: 'master', group: 'People and places' },\n",
               "  { href: '/admin/customers', label: 'Customers', area: 'master', group: 'People and places' },\n  { href: '/admin/drivers', label: 'Drivers', area: 'master', group: 'People and places' },\n", done_if="label: 'Drivers'")

# ---- docs
M = "docs/MASTER_PLAN.md"
p.replace_once(M, "**Pages named after the role (added 2026-12-13, on the instruction \"follow the master plan\"):** Vendors, Customers.",
               "**Pages named after the role (added 2026-12-13, on the instruction \"follow the master plan\"; Drivers built 2026-12-15, Phase 37):** Vendors, Customers, Drivers.", done_if="Vendors, Customers, Drivers.")
p.replace_once(M, "**Gap, not built:** a Drivers page for the Master. There is no driver data yet (no driver or team table), and section 14 said nothing driver-specific is built until the driver app decision is made. That decision is made (2026-12-15, option 2), so the page, named **Drivers**, can now be built.",
               "**Built (Phase 37, 2026-12-15):** the **Drivers** page for the Master (website, People and places): every driver on any vendor's Team with the vendor, franchise, join date and open and finished jobs. Read only; vendors invite and remove their own drivers. A franchise-level Drivers view is not built (the plan does not ask for one).", done_if="**Built (Phase 37")
p.replace_once("docs/STATUS.md", "- Phase 36C (2026-12-15):",
               "- Phase 37 (2026-12-15): the Master **Drivers** page (website `/admin/drivers`, menu group People and places; migration 0049 `admin_drivers`, Master only, not yet applied to TEST): drivers on any vendor's Team with vendor, franchise, joined date, open and finished jobs; read only. Coverage check (rule 22) for Release 1.5 is in the reply of this phase: remaining gaps are the driver photo, Safety (SOS) for drivers, push notifications for assignment and Team joins, the busy/free team map, and Join Team / Leave Team names awaiting approval.\n- Phase 36C (2026-12-15):", done_if="Phase 37 (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 37 (migration 0049): the Master Drivers page on the website (Master menu, People and places): every driver on a vendor's Team, with the vendor, franchise, join date and open and finished jobs. Read only.\n", done_if="Phase 37 (migration 0049)")
p.apply()
