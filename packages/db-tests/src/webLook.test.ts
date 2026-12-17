import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { WEB_COLOUR_KEYS, WEB_THEMES } from '@lelelolo/tokens';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const lookOf = async (who: string): Promise<{ theme: string; colours: Record<string, Record<string, string>> } | null> =>
  (await as<{ l: { theme: string; colours: Record<string, Record<string, string>> } | null }>(db, who, 'select public.get_web_look() as l'))[0]?.l ?? null;
const save = (theme: string | null, colours: unknown) => `select public.set_web_look(${theme === null ? 'null' : `'${theme}'`}, ${colours === null ? 'null' : `'${JSON.stringify(colours)}'::jsonb`})`;

beforeEach(async () => { db = await makeDb(); });

describe('website look (theme and colours) per staff member', () => {
  it('nobody has a saved look at first', async () => {
    expect(await lookOf(ID.master)).toBeNull();
    expect(await lookOf(ID.staffA)).toBeNull();
  });

  it('saves the theme and its colours together and gives them back', async () => {
    const colours = { sash: { page: '#112233', danger: '#E82646' } };
    expect(await errorOf(db, ID.master, save('sash', colours))).toBeNull();
    expect(await lookOf(ID.master)).toEqual({ theme: 'sash', colours });
  });

  it('accepts every colour name in packages/tokens and every theme, and nothing else', async () => {
    for (const t of WEB_THEMES) {
      const all = Object.fromEntries(WEB_COLOUR_KEYS.map((k) => [k, '#0A0B0C']));
      expect(await errorOf(db, ID.master, save(t, { [t]: all }))).toBeNull();
    }
    expect(await errorOf(db, ID.master, save('sash', { sash: { notAColour: '#0A0B0C' } }))).toMatch(/unknown colour/);
    expect(await errorOf(db, ID.master, save('sash', { dark: { page: '#0A0B0C' } }))).toMatch(/unknown colour/);
  });

  it('rejects bad colour values', async () => {
    for (const bad of ['red', '#12', '#1234567', '#GGGGGG', '#aabbcc', '', '123456']) expect(await errorOf(db, ID.master, save('sash', { sash: { page: bad } })), bad).toMatch(/bad colour/);
    expect(await errorOf(db, ID.master, save('sash', { sash: { page: 5 } }))).toMatch(/bad colour/);
    expect(await errorOf(db, ID.master, save('sash', ['x']))).toMatch(/bad colour/);
    expect(await lookOf(ID.master)).toBeNull(); // nothing was saved by the refused attempts
  });

  it('a missing colour list means no changes, and an unknown theme is refused', async () => {
    expect(await errorOf(db, ID.master, save('grab', null))).toBeNull();
    expect(await lookOf(ID.master)).toEqual({ theme: 'grab', colours: {} });
    expect(await errorOf(db, ID.master, save('dark', {}))).toMatch(/unknown theme/);
    expect(await errorOf(db, ID.master, save(null, {}))).toMatch(/unknown theme/);
  });

  it('Master and franchise staff keep their own colours; nobody reads another person\'s', async () => {
    expect(await errorOf(db, ID.master, save('sash', { sash: { page: '#111111' } }))).toBeNull();
    expect(await errorOf(db, ID.staffA, save('sash', { sash: { page: '#222222' } }))).toBeNull();
    expect((await lookOf(ID.master))?.colours.sash?.page).toBe('#111111');
    expect((await lookOf(ID.staffA))?.colours.sash?.page).toBe('#222222');
  });

  it('customers, providers and visitors cannot save, and visitors cannot ask', async () => {
    expect(await errorOf(db, ID.custA, save('sash', {}))).toMatch(/only website staff/);
    expect(await errorOf(db, ID.vendorA, save('sash', {}))).toMatch(/only website staff/);
    expect(await errorOf(db, 'anon', save('sash', {}))).not.toBeNull();
    expect(await errorOf(db, 'anon', 'select public.get_web_look()')).not.toBeNull();
    expect(await errorOf(db, 'anon', "select app.valid_web_colours('{}'::jsonb)")).not.toBeNull();
  });

  it('colours cannot be written to the table directly', async () => {
    expect(await errorOf(db, ID.master, save('sash', {}))).toBeNull();
    expect(await errorOf(db, ID.master, `update staff_ui_prefs set web_colours = '{"sash":{"page":"#123456"}}' where user_id = '${ID.master}'`)).not.toBeNull();
    expect((await lookOf(ID.master))?.colours).toEqual({});
  });

  it('the old theme-only save keeps the colours; reset forgets theme and colours', async () => {
    expect(await errorOf(db, ID.master, save('sash', { sash: { page: '#111111' } }))).toBeNull();
    expect(await errorOf(db, ID.master, "select public.set_web_theme('grab')")).toBeNull();
    expect(await lookOf(ID.master)).toEqual({ theme: 'grab', colours: { sash: { page: '#111111' } } });
    expect(await errorOf(db, ID.master, 'select public.reset_web_theme()')).toBeNull();
    expect(await lookOf(ID.master)).toBeNull();
  });
});
