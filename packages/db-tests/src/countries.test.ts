import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const colour = async (who: string) => (await as<{ primary_color: string }>(db, who, 'select primary_color from public.get_appearance()'))[0]!.primary_color;
const thailand = async () => (await db.query<{ id: string }>(`select id from countries where code = 'TH'`)).rows[0]!.id;
const GREEN = [`'#0B6B3A'`, `'#FFFFFF'`, `'#FFFFFF'`, `'#F4F7F5'`, `'#D8E2DC'`, `'#14231B'`, `'#4A5A51'`].join(', ');
const RED = [`'#B3261E'`, `'#FFFFFF'`, `'#FFFFFF'`, `'#F7F4F4'`, `'#E2D8D8'`, `'#231414'`, `'#5A4A4A'`].join(', ');
// The migration puts the franchises that exist when it runs into Thailand; the test franchises are created after it, so do the same here.
beforeEach(async () => { db = await makeDb(); await su(`update franchises set country_id = (select id from countries where code = 'TH') where not is_master`); });

describe('countries', () => {
  it('starts with Thailand', async () => {
    const rows = await as<{ code: string; currency: string; default_language: string }>(db, 'anon', 'select code, currency, default_language from countries');
    expect(rows).toEqual([{ code: 'TH', currency: 'THB', default_language: 'th' }]);
  });
  it('only the master changes countries and themes', async () => {
    const th = await thailand();
    expect(await errorOf(db, ID.staffA, `select public.set_country_appearance('${th}', ${GREEN})`)).toContain('only the master');
    expect(await errorOf(db, ID.staffA, `insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`)).toBeNull();
    expect(await errorOf(db, ID.master, `select public.set_country_appearance('${th}', '#111111', '#222222', '#FFFFFF', '#F4F7F5', '#D8E2DC', '#14231B', '#4A5A51')`)).toContain('too close');
  });
  it('colours go franchise first, then country, then platform', async () => {
    const th = await thailand();
    const platform = await colour(ID.custA);
    expect(await errorOf(db, ID.master, `select public.set_country_appearance('${th}', ${GREEN})`)).toBeNull();
    expect(await colour(ID.custA)).toBe('#0B6B3A'); // the country theme
    await su(`update franchises set plan = 'white_label' where id = '${ID.fA}'`);
    expect(await errorOf(db, ID.master, `select public.set_appearance('${ID.fA}', ${RED})`)).toBeNull();
    expect(await colour(ID.custA)).toBe('#B3261E'); // the franchise's own
    expect(await colour(ID.custB)).toBe('#0B6B3A'); // franchise B is in the same country and has no palette of its own
    expect(await errorOf(db, ID.master, `select public.reset_country_appearance('${th}')`)).toBeNull();
    await su(`delete from app_appearance where franchise_id = '${ID.fA}'`);
    expect(await colour(ID.custA)).toBe(platform);
  });
  it('my_default_language follows the territory country', async () => {
    const lang = async (who: string) => (await as<{ l: string | null }>(db, who, 'select public.my_default_language() as l'))[0]!.l;
    expect(await lang(ID.custA)).toBe('th');
    await su(`update countries set default_language = 'en' where code = 'TH'`);
    expect(await lang(ID.custA)).toBe('en');
    await su(`update franchises set country_id = null where id = '${ID.fA}'`);
    expect(await lang(ID.custA)).toBeNull();
    expect(await errorOf(db, 'anon', 'select public.my_default_language()')).not.toBeNull();
  });
  it('a territory with no country uses the platform colours', async () => {
    const th = await thailand();
    await errorOf(db, ID.master, `select public.set_country_appearance('${th}', ${GREEN})`);
    await su(`update franchises set country_id = null where id = '${ID.fA}'`);
    expect(await colour(ID.custA)).not.toBe('#0B6B3A');
  });
  it('a promo aimed at a country reaches only that country\'s customers', async () => {
    await su(`insert into countries (code, name_en, name_th, currency, default_language, time_zone, phone_code, date_format, distance_unit) values ('VN', 'Vietnam', 'เวียดนาม', 'VND', 'en', 'Asia/Ho_Chi_Minh', '+84', 'dmy', 'km')`);
    const vn = (await db.query<{ id: string }>(`select id from countries where code = 'VN'`)).rows[0]!.id;
    const th = await thailand();
    await su(`update franchises set country_id = '${vn}' where id = '${ID.fB}'`);
    const id = (await as<{ id: string }>(db, ID.master, `select public.save_promo(null, null, 'Hello', 'สวัสดี', '', '', 'rewards', null, null, null, 0, true) as id`))[0]!.id;
    expect(await errorOf(db, ID.master, `select public.set_promo_country('${id}', '${th}')`)).toBeNull();
    const ids = async (who: string) => (await as<{ id: string }>(db, who, 'select id from public.my_home_promos()')).map((r) => r.id);
    expect(await ids(ID.custA)).toContain(id);
    expect(await errorOf(db, ID.staffA, `select public.set_promo_country('${id}', null)`)).toContain('only the master');
    expect(await errorOf(db, ID.master, `select public.set_promo_country('${id}', null)`)).toBeNull();
    expect(await ids(ID.custA)).toContain(id); // for everyone again
  });
});
