import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { WEB_THEMES } from '@lelelolo/tokens';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const themeOf = async (who: string): Promise<string | null> => (await as<{ t: string | null }>(db, who, 'select public.get_web_theme() as t'))[0]?.t ?? null;
const save = (theme: string | null) => `select public.set_web_theme(${theme === null ? 'null' : `'${theme}'`})`;

beforeEach(async () => { db = await makeDb(); });

describe('website theme per staff member', () => {
  it('nobody has a saved theme at first (the website then uses its default)', async () => {
    expect(await themeOf(ID.master)).toBeNull();
    expect(await themeOf(ID.staffA)).toBeNull();
  });

  it('the database accepts exactly the themes in packages/tokens', async () => {
    for (const t of WEB_THEMES) {
      expect(await errorOf(db, ID.master, save(t))).toBeNull();
      expect(await themeOf(ID.master)).toBe(t);
    }
    for (const bad of ['dark', 'Sash', '', ' sash']) expect(await errorOf(db, ID.master, save(bad))).toMatch(/unknown theme/);
    expect(await errorOf(db, ID.master, save(null))).toMatch(/unknown theme/);
  });

  it('Master and franchise staff each keep their own theme', async () => {
    expect(await errorOf(db, ID.master, save('sash'))).toBeNull();
    expect(await errorOf(db, ID.staffA, save('grab'))).toBeNull();
    expect(await themeOf(ID.master)).toBe('sash');
    expect(await themeOf(ID.staffA)).toBe('grab');
    expect(await errorOf(db, ID.staffA, save('sash'))).toBeNull();
    expect(await themeOf(ID.staffA)).toBe('sash');
    expect(await themeOf(ID.master)).toBe('sash');
  });

  it('customers, providers and visitors cannot save a website theme', async () => {
    expect(await errorOf(db, ID.custA, save('sash'))).toMatch(/only website staff/);
    expect(await errorOf(db, ID.vendorA, save('sash'))).toMatch(/only website staff/);
    expect(await errorOf(db, 'anon', save('sash'))).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select public.get_web_theme()')).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select public.reset_web_theme()')).not.toBeNull();
  });

  it('a person reads only their own row and cannot write the table directly', async () => {
    expect(await errorOf(db, ID.master, save('sash'))).toBeNull();
    expect(await as(db, ID.staffA, 'select * from staff_ui_prefs')).toEqual([]);
    expect(await as(db, ID.master, 'select web_theme from staff_ui_prefs')).toEqual([{ web_theme: 'sash' }]);
    expect(await errorOf(db, ID.staffA, `insert into staff_ui_prefs (user_id, web_theme) values ('${ID.staffA}', 'sash')`)).not.toBeNull();
    expect(await errorOf(db, ID.staffA, `update staff_ui_prefs set web_theme = 'grab' where user_id = '${ID.master}'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `delete from staff_ui_prefs where user_id = '${ID.master}'`)).not.toBeNull();
    expect(await themeOf(ID.master)).toBe('sash');
  });

  it('reset forgets only the caller\'s choice', async () => {
    expect(await errorOf(db, ID.master, save('sash'))).toBeNull();
    expect(await errorOf(db, ID.staffA, save('sash'))).toBeNull();
    expect(await errorOf(db, ID.staffA, 'select public.reset_web_theme()')).toBeNull();
    expect(await themeOf(ID.staffA)).toBeNull();
    expect(await themeOf(ID.master)).toBe('sash');
    expect(await errorOf(db, ID.staffA, 'select public.reset_web_theme()')).toBeNull(); // nothing saved: still fine
  });

  it('the saved theme goes away with the account', async () => {
    const newStaff = '00000000-0000-0000-0000-0000000000a8';
    await db.exec(`reset role; insert into profiles (id, role, franchise_id, display_name, phone) values ('${newStaff}', 'franchise', '${ID.fA}', 'New staff', '+669')`);
    expect(await errorOf(db, newStaff, save('sash'))).toBeNull();
    expect(await themeOf(newStaff)).toBe('sash');
    await db.exec(`reset role; delete from profiles where id = '${newStaff}'`);
    const left = await db.query<{ n: number }>(`select count(*)::int as n from staff_ui_prefs where user_id = '${newStaff}'`);
    expect(left.rows[0]?.n).toBe(0);
  });
});
