import { beforeEach, describe, expect, it } from 'vitest';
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
