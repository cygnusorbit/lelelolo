"""Phase 39: busy/free status and finished jobs for each driver on the vendor's Team. Plan: MASTER_PLAN Release 1.5 "Vendor's own drivers and team" (line 237):
"the vendor sees the team on a map with busy/free status and completed jobs". This phase does busy/free and completed jobs in the Team list. The map is NOT built."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _i18nlib import I18nPatch

p = I18nPatch("178_team-busy-free")
p.create("supabase/migrations/0051_team_status.sql", r"""-- 0051: each Team member shows open and finished jobs (Phase 39). Busy = at least one open job (an assigned order that is not done or cancelled).
create or replace function public.my_team() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid();
begin
  if caller is null or not exists (select 1 from vendors where id = caller) then raise exception 'only vendors have a Team'; end if;
  return jsonb_build_object(
    'members', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone, 'joined_at', m.joined_at,
                           'open_jobs', (select count(*) from orders o where o.vendor_id = caller and o.assigned_driver = m.driver_id and o.status not in ('done', 'cancelled')),
                           'done_jobs', (select count(*) from orders o where o.vendor_id = caller and o.assigned_driver = m.driver_id and o.status = 'done')) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = caller), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'token', i.token, 'phone', i.phone, 'expires_at', i.expires_at, 'created_at', i.created_at) order by i.created_at desc)
                         from team_invites i where i.vendor_id = caller and i.status = 'open' and i.expires_at > now()), '[]'::jsonb));
end $$;
""")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0050_driver_push.sql'));\n",
               "  await db.exec(migration('0050_driver_push.sql'));\n  await db.exec(migration('0051_team_status.sql'));\n", done_if="0051_team_status")
p.create("packages/db-tests/src/teamStatus.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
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
""")
T = "packages/types/src/team.ts"
p.replace_once(T, "joined_at: z.string() });\nexport const TeamInviteRowSchema",
               "joined_at: z.string(), open_jobs: z.number().int().default(0), done_jobs: z.number().int().default(0) });\nexport const TeamInviteRowSchema", done_if="open_jobs")
p.replace_once(T, "export type TeamMemberView = { driverId: string; name: string | null; phone: string | null; joinedAt: string };",
               "export type TeamMemberView = { driverId: string; name: string | null; phone: string | null; joinedAt: string; openJobs: number; doneJobs: number };", done_if="openJobs: number")
p.replace_once(T, "phone: m.phone, joinedAt: m.joined_at })),", "phone: m.phone, joinedAt: m.joined_at, openJobs: m.open_jobs, doneJobs: m.done_jobs })),", done_if="openJobs: m.open_jobs")
p.replace_once("packages/types/src/team.test.ts", "phone: '+66812345678', joinedAt: 'x' }],", "phone: '+66812345678', joinedAt: 'x', openJobs: 0, doneJobs: 0 }],", done_if="openJobs: 0")
p.replace_once("apps/vendor/app/team.tsx",
               "          <Text style={{ ...nativeText.h2 }}>{teamMemberLabel(m)}</Text>\n",
               "          <Text style={{ ...nativeText.h2 }}>{teamMemberLabel(m)}</Text>\n          <Text style={{ ...nativeText.bodyMuted }}>{m.openJobs > 0 ? t('team.busy', { count: m.openJobs }) : t('team.free')} · {t('team.finished', { count: m.doneJobs })}</Text>\n", done_if="t('team.busy'")
p.add('team.busy', 'Busy: {{count}} open jobs', 'ไม่ว่าง: งานค้าง {{count}}')
p.add('team.free', 'Free', 'ว่าง')
p.add('team.finished', '{{count}} jobs finished', 'งานเสร็จแล้ว {{count}}')
p.finish()
p.replace_once("docs/STATUS.md", "- Phase 38 (2026-12-15):",
               "- Phase 39 (2026-12-15): each driver on the vendor's Team shows Busy (open jobs) or Free, and finished jobs (migration 0051, not yet applied to TEST). NOT built: the Team map (the plan, Release 1.5 line 237, wants the team on a map). It needs drivers' live location shared with the vendor outside an order, which is a privacy decision for the user.\n- Phase 38 (2026-12-15):", done_if="Phase 39 (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 39 (migration 0051): the vendor's Team list shows each driver as Busy (with open jobs) or Free, and how many jobs they finished.\n", done_if="Phase 39 (migration 0051)")
p.apply()
