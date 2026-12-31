import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { defaultLook, LOOK_LIMITS, parseLook, SERVICE_ICON_STYLES, SHADOWS, SPACES, TAB_ICON_STYLES, type Look } from '@lelelolo/tokens';
import { fromLook, LookRowSchema, toLookInput } from '@lelelolo/types';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
let th = '';
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const lit = (v: string | null) => (v === null ? 'null' : `'${v}'`);
const save = (look: object, franchise: string | null = null, country: string | null = null) => `select public.set_app_look(${lit(franchise)}, ${lit(country)}, '${JSON.stringify(look)}'::jsonb)`;
const row = (over: Partial<Look> = {}) => fromLook({ ...defaultLook, ...over });
const lookOf = async (who: string): Promise<Look | null> => {
  const rows = await as(db, who, 'select * from public.get_app_look()');
  return parseLook(toLookInput(LookRowSchema.parse(rows[0])));
};
beforeEach(async () => {
  db = await makeDb();
  await su(`update franchises set country_id = (select id from countries where code = 'TH') where not is_master`);
  th = (await db.query<{ id: string }>(`select id from countries where code = 'TH'`)).rows[0]!.id;
});

describe('app look (Appearance: Boxes, Pictures and icons, Buttons on Home)', () => {
  it('the platform starts with the standard look of packages/tokens, for everyone', async () => {
    for (const who of ['anon', ID.custA, ID.vendorA]) expect(await lookOf(who)).toEqual(defaultLook);
  });
  it('only the Master changes the platform and a Country', async () => {
    for (const who of [ID.staffA, ID.vendorA, ID.custA]) {
      expect(await errorOf(db, who, save(row()))).toMatch(/not allowed/);
      expect(await errorOf(db, who, save(row(), null, th))).toMatch(/only the master/);
      expect(await errorOf(db, who, 'select public.reset_app_look(null, null)')).not.toBeNull();
    }
    expect(await errorOf(db, 'anon', save(row()))).not.toBeNull();
    expect(await errorOf(db, ID.master, `update app_look set corner_card = 9`)).not.toBeNull(); // only through the function
  });
  it('white-label franchise first, then Country, then platform; reset goes back a step', async () => {
    expect(await errorOf(db, ID.master, save(row({ cornerControl: 0 })))).toBeNull();
    expect((await lookOf(ID.custA))?.cornerControl).toBe(0);
    expect(await errorOf(db, ID.master, save(row({ cornerControl: 10 }), null, th))).toBeNull();
    expect((await lookOf(ID.custA))?.cornerControl).toBe(10);
    expect(await errorOf(db, ID.staffA, save(row({ cornerControl: 28 }), ID.fA))).toMatch(/only white-label/);
    await su(`update franchises set plan = 'white_label' where id = '${ID.fA}'`);
    expect(await errorOf(db, ID.staffA, save(row({ cornerControl: 28 }), ID.fA))).toBeNull();
    expect((await lookOf(ID.custA))?.cornerControl).toBe(28);
    expect((await lookOf(ID.custB))?.cornerControl).toBe(10);
    expect(await errorOf(db, ID.staffA, save(row(), ID.fB))).not.toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.reset_app_look('${ID.fA}', null)`)).toBeNull();
    expect((await lookOf(ID.custA))?.cornerControl).toBe(10);
    expect(await errorOf(db, ID.master, `select public.reset_app_look(null, '${th}')`)).toBeNull();
    expect((await lookOf(ID.custA))?.cornerControl).toBe(0);
    expect(await errorOf(db, ID.master, 'select public.reset_app_look(null, null)')).toBeNull();
    expect(await lookOf(ID.custA)).toEqual(defaultLook);
  });
  it('the database takes the same values as packages/tokens and nothing else', async () => {
    const keys = { cornerControl: 'corner_control', cornerCard: 'corner_card', buttonHeight: 'button_height', serviceIconSize: 'service_icon_size' } as const;
    for (const [k, column] of Object.entries(keys) as [keyof typeof keys, string][]) {
      const [lo, hi] = LOOK_LIMITS[k];
      for (const v of [lo, hi]) expect(await errorOf(db, ID.master, save({ ...row(), [column]: v })), `${k} ${v}`).toBeNull();
      for (const v of [lo - 1, hi + 1]) expect(await errorOf(db, ID.master, save({ ...row(), [column]: v })), `${k} ${v}`).not.toBeNull();
    }
    for (const shadow of SHADOWS) expect(await errorOf(db, ID.master, save(row({ shadow })))).toBeNull();
    for (const space of SPACES) expect(await errorOf(db, ID.master, save(row({ space })))).toBeNull();
    for (const serviceIcons of SERVICE_ICON_STYLES) for (const tabIcons of TAB_ICON_STYLES) expect(await errorOf(db, ID.master, save(row({ serviceIcons, tabIcons })))).toBeNull();
    expect(await errorOf(db, ID.master, save({ ...row(), shadow: 'huge' }))).not.toBeNull();
    expect(await errorOf(db, ID.master, save({ ...row(), offer_color: 'red' }))).not.toBeNull();
    const { shadow: _left, ...missing } = row();
    expect(await errorOf(db, ID.master, save(missing))).toMatch(/every setting/);
    expect(await errorOf(db, ID.master, save({ ...row(), updated_by: ID.custA }))).toMatch(/every setting/);
    expect(await errorOf(db, ID.master, save({ ...row(), header_color: '#abcdef' }))).toBeNull();
    expect((await lookOf('anon'))?.headerColor).toBe('#ABCDEF');
  });
  it('a picture must sit in its own folder, and a franchise writes only its own', async () => {
    const at = (folder: string, file = 'bell-1797000000000.png') => `${folder}/${file}`;
    expect(await errorOf(db, ID.master, save(row({ bellPath: at('platform') })))).toBeNull();
    for (const bad of [at('platform', 'bell-1.svg'), at(th), '../x.png', at('platform', 'other-1797000000000.png')]) expect(await errorOf(db, ID.master, save(row({ bellPath: bad }))), bad).toMatch(/invalid picture path/);
    expect(await errorOf(db, ID.master, save(row({ noPhotoPath: at(th, 'nophoto-1797000000000.webp') }), null, th))).toBeNull();
    await su(`update franchises set plan = 'white_label' where id = '${ID.fA}'`);
    const put = (name: string) => `insert into storage.objects (bucket_id, name) values ('look-pictures', '${name}')`;
    expect(await errorOf(db, ID.staffA, put(at(ID.fA)))).toBeNull();
    for (const name of [at(ID.fB), at('platform')]) expect(await errorOf(db, ID.staffA, put(name))).not.toBeNull();
    expect(await errorOf(db, ID.custA, put(at(ID.fA)))).not.toBeNull();
    expect(await errorOf(db, ID.master, put(at('platform')))).toBeNull();
  });
});
