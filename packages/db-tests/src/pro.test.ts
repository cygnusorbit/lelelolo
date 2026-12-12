import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
beforeEach(async () => { db = await makeDb(); });

const master = (sql: string) => errorOf(db, ID.master, sql);
const paidMode = () => master(`select public.set_pro_settings(false, 0, array['#1494b8','#e11d48'])`);
const days = (n: number) => `now() + interval '${n} days'`;
type MyPro = { pro: boolean; everyone_pro: boolean; pro_until: string | null; theme_color: string | null; palette: string[] };
const myPro = async (who: string = ID.vendorA) => (await as<{ p: MyPro }>(db, who, `select public.my_pro() as p`))[0]!.p;
const theme = async () => (await as<{ t: string | null }>(db, 'anon', `select public.shop_theme('${ID.vendorA}') as t`))[0]!.t;

describe('the Pro switch', () => {
  it('everyone is Pro at first, so nothing is closed during the beta', async () => {
    expect(await myPro()).toMatchObject({ pro: true, everyone_pro: true, pro_until: null });
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_theme('#e11d48')`)).toBeNull();
    expect((await myPro()).theme_color).toBe('#e11d48');
  });
  it('after the Master ends it, only providers with a Pro date keep Pro tools', async () => {
    expect(await paidMode()).toBeNull();
    expect(await myPro()).toMatchObject({ pro: false, everyone_pro: false });
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_theme('#e11d48')`)).toMatch(/Pro feature/);
    expect(await errorOf(db, ID.vendorA, `select public.my_customers()`)).toMatch(/Pro feature/);
    expect(await errorOf(db, ID.vendorA, `select public.send_rebook_reminder('${ID.custA}')`)).toMatch(/Pro feature/);
    const e = (await as<{ e: { pro: boolean; days: unknown[]; best_sellers: unknown[]; visits_month: number; total: { jobs: number } } }>(db, ID.vendorA, `select public.my_earnings(30) as e`))[0]!.e;
    expect(e).toMatchObject({ pro: false, days: [], best_sellers: [], visits_month: 0, total: { jobs: 0 } });
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_theme(null)`)).toBeNull();
  });
  it('a Pro date from the Master or the franchise staff opens the tools until it passes', async () => {
    await paidMode();
    expect(await errorOf(db, ID.staffA, `select public.grant_pro('${ID.vendorA}', ${days(30)})`)).toBeNull();
    expect(await myPro()).toMatchObject({ pro: true });
    expect(await errorOf(db, ID.vendorA, `select public.my_customers()`)).toBeNull();
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_theme('#e11d48')`)).toBeNull();
    await db.exec(`update vendors set pro_until = now() - interval '1 day' where id = '${ID.vendorA}'`);
    expect(await myPro()).toMatchObject({ pro: false });
    expect(await errorOf(db, ID.vendorA, `select public.my_customers()`)).toMatch(/Pro feature/);
  });
  it('rejects bad dates, unknown providers, other franchises, customers and guests', async () => {
    expect(await master(`select public.grant_pro('${ID.vendorA}', now() - interval '1 day')`)).toMatch(/future/);
    expect(await master(`select public.grant_pro('${ID.vendorA}', ${days(2000)})`)).toMatch(/within 3 years/);
    expect(await master(`select public.grant_pro('${ID.custA}', ${days(5)})`)).toMatch(/not found/);
    expect(await errorOf(db, ID.staffA, `select public.grant_pro('${ID.vendorB}', ${days(5)})`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, `select public.grant_pro('${ID.vendorA}', ${days(5)})`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, `select public.grant_pro('${ID.vendorA}', ${days(5)})`)).toMatch(/not allowed/);
    expect(await errorOf(db, 'anon', `select public.grant_pro('${ID.vendorA}', ${days(5)})`)).not.toBeNull();
  });
  it('ending Pro with a null date works, and a grant sends the provider a notice', async () => {
    await master(`select public.grant_pro('${ID.vendorA}', ${days(10)})`);
    expect((await db.query(`select 1 from notifications where user_id = '${ID.vendorA}' and title = 'You now have Pro'`)).rows).toHaveLength(1);
    expect(await master(`select public.grant_pro('${ID.vendorA}', null)`)).toBeNull();
    expect((await db.query<{ pro_until: string | null }>(`select pro_until from vendors where id = '${ID.vendorA}'`)).rows[0]?.pro_until).toBeNull();
  });
});

describe('Pro settings', () => {
  it('only the Master changes them, and the values are checked', async () => {
    expect(await errorOf(db, ID.staffA, `select public.set_pro_settings(false, 0, array['#1494b8'])`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, `select public.set_pro_settings(false, 0, array['#1494b8'])`)).toMatch(/not allowed/);
    expect(await master(`select public.set_pro_settings(false, 51, array['#1494b8'])`)).toMatch(/0 to 50/);
    expect(await master(`select public.set_pro_settings(false, 5, array['red'])`)).toMatch(/colours look like/);
    expect(await master(`select public.set_pro_settings(false, 5, array[]::text[])`)).toMatch(/1 to 12/);
    expect(await master(`select public.set_pro_settings(false, 5, array['#000001','#000002','#000003','#000004','#000005','#000006','#000007','#000008','#000009','#00000a','#00000b','#00000c','#00000d'])`)).toMatch(/1 to 12/);
    expect(await master(`select public.set_pro_settings(null, 5, array['#1494b8'])`)).toMatch(/choose/);
    expect(await master(`select public.set_pro_settings(false, 5, array[' #1494B8 ', '#1494b8'])`)).toBeNull();
    const s = (await as<{ palette: string[]; boost_percent: number }>(db, ID.master, `select palette, boost_percent from pro_settings`))[0]!;
    expect(s).toEqual({ palette: ['#1494b8'], boost_percent: 5 });
  });
  it('the settings table is closed to everyone but the Master', async () => {
    expect(await as(db, ID.vendorA, `select * from pro_settings`)).toHaveLength(0);
    expect(await errorOf(db, ID.vendorA, `update pro_settings set everyone_pro = false`)).toMatch(/permission denied/);
    expect(await errorOf(db, 'anon', `select * from pro_settings`)).not.toBeNull();
    expect(await errorOf(db, ID.vendorA, `update vendors set pro_until = now() + interval '9 days' where id = '${ID.vendorA}'`)).toMatch(/permission denied/);
    expect(await errorOf(db, ID.vendorA, `update vendors set theme_color = '#000000' where id = '${ID.vendorA}'`)).toMatch(/permission denied/);
  });
});

describe('shop colour', () => {
  it('shows to customers only for a public, Pro shop with a colour still in the palette', async () => {
    await db.exec(`update vendors set published = true where id = '${ID.vendorA}'`);
    await paidMode();
    await master(`select public.grant_pro('${ID.vendorA}', ${days(30)})`);
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_theme('#16a34a')`)).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, `select public.set_shop_theme('#E11D48')`)).toBeNull();
    expect(await theme()).toBe('#e11d48');
    const [page] = await as<{ s: { theme_color: string | null } }>(db, 'anon', `select public.public_shop('${ID.vendorA}') as s`);
    expect(page?.s.theme_color).toBe('#e11d48');
    await master(`select public.set_pro_settings(false, 0, array['#1494b8'])`);
    expect(await theme()).toBeNull();
    await master(`select public.set_pro_settings(false, 0, array['#1494b8','#e11d48'])`);
    expect(await theme()).toBe('#e11d48');
    await db.exec(`update vendors set pro_until = now() - interval '1 day' where id = '${ID.vendorA}'`);
    expect(await theme()).toBeNull();
    await db.exec(`update vendors set pro_until = now() + interval '1 day', published = false where id = '${ID.vendorA}'`);
    expect(await theme()).toBeNull();
  });
  it('only providers set a colour', async () => {
    expect(await errorOf(db, ID.custA, `select public.set_shop_theme('#e11d48')`)).toMatch(/only providers/);
    expect(await errorOf(db, 'anon', `select public.set_shop_theme('#e11d48')`)).not.toBeNull();
  });
});

describe('search boost', () => {
  const boost = async () => (await as<{ b: { percent: number; vendor_ids: string[] } }>(db, 'anon', `select public.search_boost() as b`))[0]!.b;
  it('names nobody while everyone is Pro or the boost is 0', async () => {
    await db.exec(`update vendors set published = true, pro_until = now() + interval '5 days' where id = '${ID.vendorA}'`);
    expect(await boost()).toEqual({ percent: 0, vendor_ids: [] });
    await master(`select public.set_pro_settings(true, 20, array['#1494b8'])`);
    expect(await boost()).toEqual({ percent: 20, vendor_ids: [] });
    await master(`select public.set_pro_settings(false, 0, array['#1494b8'])`);
    expect(await boost()).toEqual({ percent: 0, vendor_ids: [] });
  });
  it('names public Pro providers when the boost is on and Pro is paid', async () => {
    await db.exec(`update vendors set published = true, pro_until = now() + interval '5 days' where id = '${ID.vendorA}'`);
    await master(`select public.set_pro_settings(false, 20, array['#1494b8'])`);
    expect(await boost()).toEqual({ percent: 20, vendor_ids: [ID.vendorA] });
    await db.exec(`update vendors set pro_until = now() - interval '1 day' where id = '${ID.vendorA}'`);
    expect((await boost()).vendor_ids).toEqual([]);
  });
});

describe('Pro roster', () => {
  const roster = async (who: string) => (await as<{ r: { id: string; shop_name: string; pro: boolean; pro_until: string | null }[] }>(db, who, `select public.pro_roster() as r`))[0]!.r;
  it('staff see their franchise, the Master sees all approved providers, others see none', async () => {
    const staff = await roster(ID.staffA);
    expect(staff.map((r) => r.id)).toContain(ID.vendorA);
    expect(staff.map((r) => r.id)).not.toContain(ID.vendorB);
    expect((await roster(ID.master)).map((r) => r.id)).toContain(ID.vendorA);
    expect(await roster(ID.custA)).toEqual([]);
    expect(await errorOf(db, 'anon', `select public.pro_roster()`)).not.toBeNull();
  });
});
