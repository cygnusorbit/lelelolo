"""Phase 35A: Team and Driver mode, database part. A vendor invites drivers into its Team by phone number or by a QR code (migration 0046);
a driver accepts and becomes role driver; shared types and API for the vendor app (screens come in 35B)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("170_team-drivers-db")

p.create("supabase/migrations/0046_team_drivers.sql", r"""-- 0046: Team and Driver mode, part 1 (Phase 35A). Plan: Release 1.5, "Vendor's own drivers and team" (Pro "Team").
-- A vendor invites a driver by phone number or by a QR code. The driver signs in to the vendor app with their own phone, accepts, and becomes
-- role 'driver'. One driver belongs to one vendor's Team at a time. Assigning orders and the driver's own screens come in Phase 36.
-- Both tables are closed: the apps use the functions below only. Limits (my call, change here): 10 drivers per Team, 20 open invitations, 7 days to accept.

create table team_members (
  vendor_id uuid not null references vendors(id) on delete cascade,
  driver_id uuid not null references profiles(id) on delete cascade,
  joined_at timestamptz not null default now(),
  primary key (vendor_id, driver_id)
);
create unique index team_members_one_team_per_driver on team_members (driver_id);

create table team_invites (
  id uuid primary key default gen_random_uuid(),
  vendor_id uuid not null references vendors(id) on delete cascade,
  token text not null unique default substr(replace(gen_random_uuid()::text, '-', ''), 1, 16) check (token ~ '^[0-9a-f]{16}$'),
  phone text check (phone is null or phone ~ '^[0-9]{8,15}$'),           -- digits only; null = a QR invitation anyone with the code can accept (once)
  status text not null default 'open' check (status in ('open', 'accepted', 'revoked')),
  expires_at timestamptz not null default now() + interval '7 days',
  accepted_by uuid references profiles(id) on delete set null,
  created_at timestamptz not null default now()
);
create index team_invites_vendor on team_invites (vendor_id, status);

alter table team_members enable row level security;
alter table team_invites enable row level security;
revoke all on team_members, team_invites from anon, authenticated;

-- ===== Phone helpers: digits only, and "the same number" however it is written (0800000001, +66 80 000 0001, 66800000001) =====
create function app.digits(p text) returns text language sql immutable set search_path = public as $$
  select regexp_replace(coalesce(p, ''), '[^0-9]', '', 'g')
$$;
create function app.same_phone(a text, b text) returns boolean language sql immutable set search_path = public as $$
  select length(ltrim(app.digits(a), '0')) >= 8 and length(ltrim(app.digits(b), '0')) >= 8 and (
    ltrim(app.digits(a), '0') = ltrim(app.digits(b), '0')
    or right(ltrim(app.digits(b), '0'), length(ltrim(app.digits(a), '0'))) = ltrim(app.digits(a), '0')
    or right(ltrim(app.digits(a), '0'), length(ltrim(app.digits(b), '0'))) = ltrim(app.digits(b), '0'))
$$;
-- A shop that was really set up: a name, or sent for approval, or published, or with offers or orders. A new vendor-app sign-up only has an empty row.
create function app.has_shop(p_id uuid) returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from vendors v where v.id = p_id and (btrim(v.shop_name) <> '' or v.approval_status::text <> 'draft' or v.published
    or exists (select 1 from offers o where o.vendor_id = v.id) or exists (select 1 from orders o where o.vendor_id = v.id)))
$$;
revoke all on function app.digits(text), app.same_phone(text, text), app.has_shop(uuid) from public, anon, authenticated;

-- ===== The vendor side =====
create function public.create_team_invite(p_phone text default null) returns text
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); v vendors%rowtype; d text := nullif(app.digits(p_phone), ''); t text;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into v from vendors where id = caller;
  if v.id is null or not v.approved then raise exception 'only approved vendors can invite a driver'; end if;
  if not app.is_pro(caller) then raise exception 'this is a Pro feature'; end if;
  if btrim(coalesce(p_phone, '')) <> '' and (d is null or length(d) not between 8 and 15) then raise exception 'write the phone number with 8 to 15 digits'; end if;
  if (select count(*) from team_members where vendor_id = caller) >= 10 then raise exception 'your Team is full'; end if;
  if d is not null then update team_invites set status = 'revoked' where vendor_id = caller and status = 'open' and phone = d; end if;
  if (select count(*) from team_invites where vendor_id = caller and status = 'open' and expires_at > now()) >= 20 then
    raise exception 'too many open invitations; cancel some first';
  end if;
  insert into team_invites (vendor_id, phone) values (caller, d) returning token into t;
  return t;
end $$;

create function public.revoke_team_invite(p_invite uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  update team_invites set status = 'revoked' where id = p_invite and vendor_id = auth.uid() and status = 'open';
  if not found then raise exception 'invitation not found'; end if;
end $$;

create function public.my_team() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid();
begin
  if caller is null or not exists (select 1 from vendors where id = caller) then raise exception 'only vendors have a Team'; end if;
  return jsonb_build_object(
    'members', coalesce((select jsonb_agg(jsonb_build_object('driver_id', m.driver_id, 'name', p.display_name, 'phone', p.phone, 'joined_at', m.joined_at) order by m.joined_at)
                         from team_members m join profiles p on p.id = m.driver_id where m.vendor_id = caller), '[]'::jsonb),
    'invites', coalesce((select jsonb_agg(jsonb_build_object('id', i.id, 'token', i.token, 'phone', i.phone, 'expires_at', i.expires_at, 'created_at', i.created_at) order by i.created_at desc)
                         from team_invites i where i.vendor_id = caller and i.status = 'open' and i.expires_at > now()), '[]'::jsonb));
end $$;

create function public.remove_team_member(p_driver uuid) returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from team_members where vendor_id = auth.uid() and driver_id = p_driver;
  if not found then raise exception 'that person is not on your Team'; end if;
  update profiles set role = 'vendor' where id = p_driver and role = 'driver';
  insert into vendors (id, franchise_id) select id, franchise_id from profiles where id = p_driver and role = 'vendor' and franchise_id is not null on conflict (id) do nothing;
end $$;

-- ===== The driver side =====
-- Invitations written for this person's phone number (the app offers them after sign-in).
create function public.my_team_invites_for_me() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role not in ('vendor', 'driver') or app.has_shop(caller) or exists (select 1 from team_members where driver_id = caller) then
    return '[]'::jsonb;
  end if;
  return coalesce((select jsonb_agg(jsonb_build_object('token', i.token, 'shop_name', v.shop_name) order by i.created_at desc)
                   from team_invites i join vendors v on v.id = i.vendor_id
                   where i.status = 'open' and i.expires_at > now() and i.phone is not null and v.approved and app.same_phone(i.phone, me.phone)), '[]'::jsonb);
end $$;

create function public.accept_team_invite(p_token text) returns jsonb
language plpgsql security definer set search_path = public as $$
declare caller uuid := auth.uid(); me profiles%rowtype; inv team_invites%rowtype; v vendors%rowtype;
begin
  if caller is null then raise exception 'sign in first'; end if;
  select * into me from profiles where id = caller;
  if me.id is null or me.role not in ('vendor', 'driver') then raise exception 'a customer account cannot join a Team; sign in to the vendor app with another phone number'; end if;
  if app.has_shop(caller) then raise exception 'this phone already has a shop, so it cannot join a Team'; end if;
  if exists (select 1 from team_members where driver_id = caller) then raise exception 'you are already on a Team; leave it first'; end if;
  select * into inv from team_invites where token = p_token for update;
  if inv.id is null or inv.status <> 'open' or inv.expires_at <= now() then raise exception 'this invitation is not valid any more'; end if;
  if inv.phone is not null and not app.same_phone(inv.phone, me.phone) then raise exception 'this invitation is for another phone number'; end if;
  select * into v from vendors where id = inv.vendor_id;
  if v.id is null or not v.approved then raise exception 'this invitation is not valid any more'; end if;
  if (select count(*) from team_members where vendor_id = v.id) >= 10 then raise exception 'this Team is full'; end if;
  insert into team_members (vendor_id, driver_id) values (v.id, caller);
  update team_invites set status = 'accepted', accepted_by = caller where id = inv.id;
  update profiles set role = 'driver', franchise_id = v.franchise_id where id = caller;
  delete from vendors where id = caller;                    -- the empty shop row of a new sign-up; a driver is not a vendor
  return jsonb_build_object('vendor_id', v.id, 'shop_name', v.shop_name);
end $$;

create function public.my_driver_info() returns jsonb
language plpgsql stable security definer set search_path = public as $$
declare r jsonb;
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  select jsonb_build_object('vendor_id', v.id, 'shop_name', v.shop_name, 'joined_at', m.joined_at) into r
  from team_members m join vendors v on v.id = m.vendor_id where m.driver_id = auth.uid();
  return r;
end $$;

create function public.leave_team() returns void
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  delete from team_members where driver_id = auth.uid();
  if not found then raise exception 'you are not on a Team'; end if;
  update profiles set role = 'vendor' where id = auth.uid() and role = 'driver';
  insert into vendors (id, franchise_id) select id, franchise_id from profiles where id = auth.uid() and role = 'vendor' and franchise_id is not null on conflict (id) do nothing;
end $$;

revoke all on function public.create_team_invite(text), public.revoke_team_invite(uuid), public.my_team(), public.remove_team_member(uuid),
  public.my_team_invites_for_me(), public.accept_team_invite(text), public.my_driver_info(), public.leave_team() from public, anon;
grant execute on function public.create_team_invite(text), public.revoke_team_invite(uuid), public.my_team(), public.remove_team_member(uuid),
  public.my_team_invites_for_me(), public.accept_team_invite(text), public.my_driver_info(), public.leave_team() to authenticated;
""")
p.replace_once("packages/db-tests/src/harness.ts",
    "  await db.exec(migration('0045_payment_methods_switch.sql'));\n",
    "  await db.exec(migration('0045_payment_methods_switch.sql'));\n  await db.exec(migration('0046_team_drivers.sql'));\n",
    done_if="0046_team_drivers")

p.create("packages/db-tests/src/team.test.ts", r"""import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

type Team = { members: { driver_id: string; name: string | null; phone: string | null }[]; invites: { id: string; token: string; phone: string | null }[] };
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const invite = async (who: string, phone?: string) => (await as<{ t: string }>(db, who, `select public.create_team_invite(${phone === undefined ? '' : `'${phone}'`}) as t`))[0]!.t;
const team = async (who: string = ID.vendorA) => (await as<{ t: Team }>(db, who, 'select public.my_team() as t'))[0]!.t;
const accept = (who: string, token: string) => as<{ r: { vendor_id: string; shop_name: string } }>(db, who, `select public.accept_team_invite('${token}') as r`);
const roleOf = async (id: string) => (await db.query<{ role: string }>(`select role from profiles where id = '${id}'`)).rows[0]!.role;
/** A person who just signed up in the vendor app: role vendor, no shop yet. */
const newDriver = async (phone: string) => {
  const u = await db.query<{ id: string }>(`insert into auth.users (phone, raw_user_meta_data) values ('${phone}', '{"role":"vendor"}'::jsonb) returning id`);
  return u.rows[0]!.id;
};

describe('Team: inviting', () => {
  it('only an approved vendor can invite, and only with Pro', async () => {
    expect(await errorOf(db, ID.custA, `select public.create_team_invite()`)).toContain('only approved vendors');
    expect(await errorOf(db, ID.vendorB, `select public.create_team_invite()`)).toContain('only approved vendors');
    expect(await errorOf(db, 'anon', `select public.create_team_invite()`)).not.toBeNull();
    await su(`update pro_settings set everyone_pro = false`);
    expect(await errorOf(db, ID.vendorA, `select public.create_team_invite()`)).toContain('Pro feature');
    await su(`update vendors set pro_until = now() + interval '30 days' where id = '${ID.vendorA}'`);
    expect(await errorOf(db, ID.vendorA, `select public.create_team_invite()`)).toBeNull();
  });

  it('checks the phone number, replaces an older invitation for the same number, and limits open invitations', async () => {
    expect(await errorOf(db, ID.vendorA, `select public.create_team_invite('12345')`)).toContain('8 to 15 digits');
    expect(await errorOf(db, ID.vendorA, `select public.create_team_invite('abc')`)).toContain('8 to 15 digits');
    const first = await invite(ID.vendorA, '081 234 5678');
    const second = await invite(ID.vendorA, '0812345678');
    expect(first).not.toBe(second);
    const t = await team();
    expect(t.invites.map((i) => i.token)).toEqual([second]);
    expect(t.invites[0]!.phone).toBe('0812345678');
    for (let i = 0; i < 19; i++) await invite(ID.vendorA);
    expect(await errorOf(db, ID.vendorA, `select public.create_team_invite()`)).toContain('too many open invitations');
  });

  it('a vendor can cancel an invitation, but only their own', async () => {
    const tok = await invite(ID.vendorA);
    const id = (await team()).invites[0]!.id;
    expect(await errorOf(db, ID.vendorA2, `select public.revoke_team_invite('${id}')`)).toContain('not found');
    expect(await errorOf(db, ID.vendorA, `select public.revoke_team_invite('${id}')`)).toBeNull();
    expect((await team()).invites).toHaveLength(0);
    const d = await newDriver('+66811111111');
    expect(await errorOf(db, d, `select public.accept_team_invite('${tok}')`)).toContain('not valid any more');
  });
});

describe('Team: joining as a driver', () => {
  it('a phone invitation can be accepted only from that phone, however the number was written', async () => {
    const tok = await invite(ID.vendorA, '0812345678');
    const other = await newDriver('+66899999999');
    expect(await errorOf(db, other, `select public.accept_team_invite('${tok}')`)).toContain('another phone number');
    const driver = await newDriver('+66812345678');
    const offered = (await as<{ o: { token: string; shop_name: string }[] }>(db, driver, 'select public.my_team_invites_for_me() as o'))[0]!.o;
    expect(offered).toEqual([{ token: tok, shop_name: 'Shop A' }]);
    expect((await as<{ o: unknown[] }>(db, other, 'select public.my_team_invites_for_me() as o'))[0]!.o).toEqual([]);
    expect((await accept(driver, tok))[0]!.r).toEqual({ vendor_id: ID.vendorA, shop_name: 'Shop A' });
    expect(await roleOf(driver)).toBe('driver');
    expect((await db.query<{ f: string }>(`select franchise_id f from profiles where id = '${driver}'`)).rows[0]!.f).toBe(ID.fA);
    const t = await team();
    expect(t.members.map((m) => m.driver_id)).toEqual([driver]);
    expect(t.members[0]!.phone).toBe('+66812345678');
    expect(t.invites).toHaveLength(0);
    expect(await errorOf(db, driver, `select public.accept_team_invite('${tok}')`)).toContain('already on a Team');
    const info = (await as<{ i: { vendor_id: string; shop_name: string } }>(db, driver, 'select public.my_driver_info() as i'))[0]!.i;
    expect(info).toMatchObject({ vendor_id: ID.vendorA, shop_name: 'Shop A' });
  });

  it('a QR invitation (no phone) works once, for anyone who has just signed up in the vendor app', async () => {
    const tok = await invite(ID.vendorA);
    const a = await newDriver('+66822222222');
    const b = await newDriver('+66833333333');
    expect((await accept(a, tok))[0]!.r.shop_name).toBe('Shop A');
    expect(await errorOf(db, b, `select public.accept_team_invite('${tok}')`)).toContain('not valid any more');
    expect(await errorOf(db, b, `select public.accept_team_invite('0123456789abcdef')`)).toContain('not valid any more');
  });

  it('refuses customers, people who already have a shop, and expired invitations', async () => {
    const tok = await invite(ID.vendorA);
    expect(await errorOf(db, ID.custA, `select public.accept_team_invite('${tok}')`)).toContain('customer account');
    expect(await errorOf(db, ID.vendorA2, `select public.accept_team_invite('${tok}')`)).toContain('already has a shop');
    await su(`update team_invites set expires_at = now() - interval '1 minute'`);
    const d = await newDriver('+66844444444');
    expect(await errorOf(db, d, `select public.accept_team_invite('${tok}')`)).toContain('not valid any more');
    expect((await team()).invites).toHaveLength(0);
  });

  it('a Team holds up to ten drivers', async () => {
    for (let i = 0; i < 10; i++) { const d = await newDriver(`+6850000000${i}`); await accept(d, await invite(ID.vendorA)); }
    expect(await errorOf(db, ID.vendorA, `select public.create_team_invite()`)).toContain('Team is full');
  });
});

describe('Team: leaving and removing', () => {
  it('a driver can leave, and the vendor can remove a driver; both go back to a plain vendor-app account', async () => {
    const a = await newDriver('+66855555551');
    const b = await newDriver('+66855555552');
    const shops = async (id: string) => Number((await db.query<{ n: string }>(`select count(*) n from vendors where id = '${id}'`)).rows[0]!.n);
    expect(await shops(a)).toBe(1);
    await accept(a, await invite(ID.vendorA));
    await accept(b, await invite(ID.vendorA));
    expect(await shops(a)).toBe(0); // a driver is not a vendor: the empty shop row of the new sign-up is gone
    expect(await errorOf(db, a, `select public.leave_team()`)).toBeNull();
    expect(await roleOf(a)).toBe('vendor');
    expect(await shops(a)).toBe(1); // and it comes back when the person leaves
    expect(await errorOf(db, a, `select public.leave_team()`)).toContain('not on a Team');
    expect(await errorOf(db, ID.vendorA2, `select public.remove_team_member('${b}')`)).toContain('not on your Team');
    expect(await errorOf(db, ID.vendorA, `select public.remove_team_member('${b}')`)).toBeNull();
    expect(await roleOf(b)).toBe('vendor');
    expect((await team()).members).toHaveLength(0);
    expect((await as<{ i: unknown }>(db, a, 'select public.my_driver_info() as i'))[0]!.i).toBeNull();
    await accept(a, await invite(ID.vendorA2));
    expect((await team(ID.vendorA2)).members.map((m) => m.driver_id)).toEqual([a]);
  });

  it('the tables are closed, and only vendors read a Team', async () => {
    expect(await errorOf(db, ID.vendorA, 'select * from team_members')).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, 'select * from team_invites')).toMatch(/permission denied/);
    expect(await errorOf(db, ID.custA, 'select public.my_team()')).toContain('only vendors have a Team');
    expect(await errorOf(db, 'anon', 'select public.my_team()')).not.toBeNull();
  });
});
""")

p.create("packages/types/src/team.ts", r"""import { z } from 'zod';

/** A Team invitation code: 16 hex characters, the same shape as a vendor invitation code. */
export const TEAM_INVITE_TOKEN = /^[0-9a-f]{16}$/;

export const TeamMemberRowSchema = z.object({ driver_id: z.string().uuid(), name: z.string().nullable(), phone: z.string().nullable(), joined_at: z.string() });
export const TeamInviteRowSchema = z.object({ id: z.string().uuid(), token: z.string().regex(TEAM_INVITE_TOKEN), phone: z.string().nullable(), expires_at: z.string(), created_at: z.string() });
export const MyTeamRowSchema = z.object({ members: z.array(TeamMemberRowSchema), invites: z.array(TeamInviteRowSchema) });
export const OfferedTeamInviteRowSchema = z.object({ token: z.string().regex(TEAM_INVITE_TOKEN), shop_name: z.string() });
export const JoinedTeamRowSchema = z.object({ vendor_id: z.string().uuid(), shop_name: z.string() });
export const DriverInfoRowSchema = z.object({ vendor_id: z.string().uuid(), shop_name: z.string(), joined_at: z.string() }).nullable();

export type TeamMemberView = { driverId: string; name: string | null; phone: string | null; joinedAt: string };
export type TeamInviteView = { id: string; token: string; phone: string | null; expiresAt: string; createdAt: string };
export type MyTeamView = { members: TeamMemberView[]; invites: TeamInviteView[] };
export type OfferedTeamInvite = { token: string; shopName: string };
export type JoinedTeam = { vendorId: string; shopName: string };
export type DriverInfoView = { vendorId: string; shopName: string; joinedAt: string };

export const toMyTeamView = (row: z.infer<typeof MyTeamRowSchema>): MyTeamView => ({
  members: row.members.map((m) => ({ driverId: m.driver_id, name: m.name, phone: m.phone, joinedAt: m.joined_at })),
  invites: row.invites.map((i) => ({ id: i.id, token: i.token, phone: i.phone, expiresAt: i.expires_at, createdAt: i.created_at })),
});
export const toOfferedTeamInvite = (row: z.infer<typeof OfferedTeamInviteRowSchema>): OfferedTeamInvite => ({ token: row.token, shopName: row.shop_name });
export const toJoinedTeam = (row: z.infer<typeof JoinedTeamRowSchema>): JoinedTeam => ({ vendorId: row.vendor_id, shopName: row.shop_name });
export const toDriverInfoView = (row: z.infer<typeof DriverInfoRowSchema>): DriverInfoView | null =>
  row === null ? null : { vendorId: row.vendor_id, shopName: row.shop_name, joinedAt: row.joined_at };

/** What the vendor shows a driver: the person's name when they have one, else their phone number. */
export const teamMemberLabel = (m: Pick<TeamMemberView, 'name' | 'phone'>): string => m.name ?? m.phone ?? '';

/** The web page for a Team invitation (shown when the phone camera scans the QR code). */
export const teamInviteLink = (base: string, token: string): string => `${base.replace(/\/+$/, '')}/team/${token}`;
/** Opens the vendor app on the Team invitation when it is installed (the vendor app's own address scheme). */
export const partnerAppTeamUrl = (token: string): string => `lelelolo-partner://team/${token}`;

/** The same check the database makes on a typed phone number: empty (a QR invitation) or 8 to 15 digits, with spaces, dashes, brackets and a leading plus allowed. */
export const teamPhoneProblem = (raw: string): boolean => {
  const text = raw.trim();
  if (text === '') return false;
  if (!/^[+0-9 ().-]+$/.test(text)) return true;
  const digits = text.replace(/[^0-9]/g, '').length;
  return digits < 8 || digits > 15;
};
""")
p.create("packages/types/src/team.test.ts", r"""import { describe, expect, it } from 'vitest';
import { DriverInfoRowSchema, MyTeamRowSchema, partnerAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, toDriverInfoView, toMyTeamView } from './team';

const ID = '00000000-0000-4000-8000-000000000001';

describe('Team views', () => {
  it('turns the database answer into camelCase and rejects a code that is not 16 hex characters', () => {
    const ok = MyTeamRowSchema.parse({ members: [{ driver_id: ID, name: null, phone: '+66812345678', joined_at: 'x' }], invites: [{ id: ID, token: '0123456789abcdef', phone: null, expires_at: 'y', created_at: 'z' }] });
    expect(toMyTeamView(ok)).toEqual({
      members: [{ driverId: ID, name: null, phone: '+66812345678', joinedAt: 'x' }],
      invites: [{ id: ID, token: '0123456789abcdef', phone: null, expiresAt: 'y', createdAt: 'z' }],
    });
    expect(MyTeamRowSchema.safeParse({ members: [], invites: [{ id: ID, token: 'nope', phone: null, expires_at: 'y', created_at: 'z' }] }).success).toBe(false);
  });
  it('reads "not on a Team" as null', () => {
    expect(toDriverInfoView(DriverInfoRowSchema.parse(null))).toBeNull();
    expect(toDriverInfoView(DriverInfoRowSchema.parse({ vendor_id: ID, shop_name: 'Shop', joined_at: 'x' }))).toEqual({ vendorId: ID, shopName: 'Shop', joinedAt: 'x' });
  });
  it('labels a driver by name, else by phone', () => {
    expect(teamMemberLabel({ name: 'Somchai', phone: '+668' })).toBe('Somchai');
    expect(teamMemberLabel({ name: null, phone: '+66812345678' })).toBe('+66812345678');
    expect(teamMemberLabel({ name: null, phone: null })).toBe('');
  });
  it('builds the web link and the vendor-app link', () => {
    expect(teamInviteLink('https://x.test/', '0123456789abcdef')).toBe('https://x.test/team/0123456789abcdef');
    expect(partnerAppTeamUrl('0123456789abcdef')).toBe('lelelolo-partner://team/0123456789abcdef');
  });
  it('checks a typed phone number like the database does', () => {
    for (const ok of ['', '  ', '0812345678', '+66 81 234 5678', '(02) 123-4567']) expect(teamPhoneProblem(ok), ok).toBe(false);
    for (const bad of ['12345', 'abc', '0812345678x', '1234567890123456']) expect(teamPhoneProblem(bad), bad).toBe(true);
  });
});
""")
p.replace_once("packages/types/src/index.ts", "export * from './translate';\n", "export * from './translate';\nexport * from './team';\n", done_if="export * from './team';")

p.create("packages/supabase/src/team.ts", r"""import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  DriverInfoRowSchema, JoinedTeamRowSchema, MyTeamRowSchema, OfferedTeamInviteRowSchema, TEAM_INVITE_TOKEN, toDriverInfoView, toJoinedTeam, toMyTeamView, toOfferedTeamInvite,
  type DriverInfoView, type JoinedTeam, type MyTeamView, type OfferedTeamInvite,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

/** The vendor's Team and Driver mode (migration 0046). Both tables are closed; everything goes through database functions. */
export const createTeamApi = (client: SupabaseClient) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    /** Vendor: the drivers on the Team and the invitations still open. */
    async myTeam(): Promise<ApiResult<MyTeamView>> {
      const { data, error } = await client.rpc('my_team');
      if (error) return failed(error);
      const parsed = MyTeamRowSchema.safeParse(data);
      return parsed.success ? ok(toMyTeamView(parsed.data)) : unexpected();
    },
    /** Vendor: a new invitation. With a phone number only that phone can accept it; with none it is a QR invitation. Answers with the code. */
    async createInvite(phone: string | null): Promise<ApiResult<string>> {
      const { data, error } = await client.rpc('create_team_invite', { p_phone: phone === null || phone.trim() === '' ? null : phone.trim() });
      if (error) return failed(error);
      const parsed = z.string().regex(TEAM_INVITE_TOKEN).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    revokeInvite: (inviteId: string): Promise<ApiResult<null>> => call('revoke_team_invite', { p_invite: inviteId }),
    removeMember: (driverId: string): Promise<ApiResult<null>> => call('remove_team_member', { p_driver: driverId }),
    /** Driver (or a new vendor-app sign-up): invitations written for this phone number. */
    async invitesForMe(): Promise<ApiResult<OfferedTeamInvite[]>> {
      const { data, error } = await client.rpc('my_team_invites_for_me');
      if (error) return failed(error);
      const parsed = z.array(OfferedTeamInviteRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toOfferedTeamInvite)) : unexpected();
    },
    async accept(token: string): Promise<ApiResult<JoinedTeam>> {
      if (!TEAM_INVITE_TOKEN.test(token)) return unexpected();
      const { data, error } = await client.rpc('accept_team_invite', { p_token: token });
      if (error) return failed(error);
      const parsed = JoinedTeamRowSchema.safeParse(data);
      return parsed.success ? ok(toJoinedTeam(parsed.data)) : unexpected();
    },
    /** Driver: the vendor this driver works for, or null when not on a Team. */
    async myDriverInfo(): Promise<ApiResult<DriverInfoView | null>> {
      const { data, error } = await client.rpc('my_driver_info');
      if (error) return failed(error);
      const parsed = DriverInfoRowSchema.safeParse(data);
      return parsed.success ? ok(toDriverInfoView(parsed.data)) : unexpected();
    },
    leave: (): Promise<ApiResult<null>> => call('leave_team'),
  };
};
export type TeamApi = ReturnType<typeof createTeamApi>;
""")
p.replace_once("packages/supabase/src/index.ts", "export * from './billing';\n", "export * from './billing';\nexport * from './team';\n", done_if="export * from './team';")
p.replace_once("packages/supabase/src/hooks.ts", "import { createCampaignApi, type CampaignApi } from './campaigns';\n",
    "import { createCampaignApi, type CampaignApi } from './campaigns';\nimport { createTeamApi, type TeamApi } from './team';\n", done_if="import { createTeamApi")
p.replace_once("packages/supabase/src/hooks.ts", "billing: BillingApi; translate: TranslateApi };", "billing: BillingApi; translate: TranslateApi; team: TeamApi };", done_if="translate: TranslateApi; team: TeamApi")
p.replace_once("packages/supabase/src/hooks.ts", "translate: createTranslateApi(client) } : null), [client]);", "translate: createTranslateApi(client), team: createTeamApi(client) } : null), [client]);", done_if="team: createTeamApi(client)")

p.replace_once("docs/STATUS.md", "- Agreed scope (2026-12-15, user):",
    "- Phase 35A (2026-12-15): Team and Driver mode, database part (migration 0046, not yet applied to TEST): tables `team_members` and `team_invites` (closed), functions `create_team_invite` (phone or QR, Pro, approved vendors, max 10 drivers and 20 open invitations, 7 days), `revoke_team_invite`, `my_team`, `remove_team_member`, `my_team_invites_for_me`, `accept_team_invite` (turns the profile into role driver; refuses customers and people with a shop), `my_driver_info`, `leave_team`. Shared types (`packages/types/src/team.ts`) and `apis.team`. Names approved by the user 2026-12-15: Team, Driver mode, Invite a driver, Assign. Not built yet (35B): the vendor app Team screen with the QR code, the driver's accept screen and Driver mode shell, the `lelelolo-partner://team/<code>` route, the website page `/team/<code>`, Thai and English text. Phase 36: assign orders, driver's jobs, On my way, photos. No push to the vendor when a driver accepts. Unreleased.\n"
    "- Agreed scope (2026-12-15, user):", done_if="- Phase 35A (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
    "  == Unreleased (goes into the next major push) ==\n"
    "  2026-12-15  Phase 35A (migration 0046): database, types and API for the vendor Team and Driver mode. A vendor invites a driver by phone number or QR code; the driver accepts and becomes role driver; one Team per driver; Pro feature; limits of 10 drivers and 20 open invitations. Screens come in 35B.\n",
    done_if="Phase 35A (migration 0046)")
p.apply()
