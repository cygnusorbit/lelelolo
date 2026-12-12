import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { FONT_FAMILIES, FONT_WEIGHT_STYLES, TEXT_SCALE_MAX, TEXT_SCALE_MIN, defaultTypography, parseTypography } from '@lelelolo/tokens';
import { TypographyRowSchema, toTypographyInput } from '@lelelolo/types';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const lit = (v: string | null) => (v === null ? 'null' : `'${v}'`);
const setText = (franchise: string | null, scale = 100, weight = 'standard', family = 'system') => `select public.set_typography(${lit(franchise)}, ${scale}, '${weight}', '${family}')`;
type Row = { text_scale_pct: number; font_weight: string; font_family: string; scope_franchise: string | null };
const textFor = async (who: string): Promise<Row | undefined> => (await as<Row>(db, who, 'select * from public.get_typography()'))[0];
const whiteLabel = (id: string) => su(`update franchises set plan = 'white_label' where id = '${id}'`);

beforeEach(async () => { db = await makeDb(); });

describe('app text settings', () => {
  it('the platform default is stored, public, and equals packages/tokens', async () => {
    expect(await textFor('anon')).toEqual({ text_scale_pct: defaultTypography.textScalePct, font_weight: defaultTypography.weight, font_family: defaultTypography.family, scope_franchise: null });
  });

  it('the database limits are the same as the ones in packages/tokens', async () => {
    expect(await errorOf(db, ID.master, setText(null, TEXT_SCALE_MIN - 1))).toMatch(/between 85 and 130/);
    expect(await errorOf(db, ID.master, setText(null, TEXT_SCALE_MAX + 1))).toMatch(/between 85 and 130/);
    expect(await errorOf(db, ID.master, setText(null, TEXT_SCALE_MIN))).toBeNull();
    expect(await errorOf(db, ID.master, setText(null, TEXT_SCALE_MAX))).toBeNull();
    for (const w of FONT_WEIGHT_STYLES) expect(await errorOf(db, ID.master, setText(null, 100, w))).toBeNull();
    for (const f of FONT_FAMILIES) expect(await errorOf(db, ID.master, setText(null, 100, 'standard', f))).toBeNull();
    expect(await errorOf(db, ID.master, setText(null, 100, 'heavy'))).toMatch(/light, standard or bold/);
    expect(await errorOf(db, ID.master, setText(null, 100, 'standard', 'comic_sans'))).toMatch(/unknown font/);
    expect(await errorOf(db, ID.master, "select public.set_typography(null, null, 'standard', 'system')")).not.toBeNull();
  });

  it('only the Master changes the platform text; reset puts the standard back', async () => {
    expect(await errorOf(db, ID.staffA, setText(null, 110))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, setText(null, 110))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, setText(null, 110))).toMatch(/not allowed/);
    expect(await errorOf(db, 'anon', setText(null, 110))).not.toBeNull();
    expect(await errorOf(db, ID.master, setText(null, 115, 'bold', 'prompt'))).toBeNull();
    for (const who of [ID.custA, ID.vendorA, 'anon']) expect(await textFor(who)).toMatchObject({ text_scale_pct: 115, font_weight: 'bold', font_family: 'prompt', scope_franchise: null });
    expect(await errorOf(db, ID.vendorA, 'select public.reset_typography(null)')).toMatch(/not allowed/);
    expect(await errorOf(db, ID.master, 'select public.reset_typography(null)')).toBeNull();
    expect(await textFor('anon')).toMatchObject({ text_scale_pct: 100, font_weight: 'standard', font_family: 'system' });
  });

  it('a white-label franchise has its own text; the others use the platform text', async () => {
    await db.exec('reset role');
    expect(await errorOf(db, ID.staffA, setText(ID.fA, 120))).toMatch(/only white-label franchises/);
    await whiteLabel(ID.fA);
    expect(await errorOf(db, ID.master, setText(null, 90, 'light', 'sarabun'))).toBeNull();
    expect(await errorOf(db, ID.staffA, setText(ID.fA, 120, 'bold', 'noto_sans_thai'))).toBeNull();
    expect(await textFor(ID.custA)).toMatchObject({ text_scale_pct: 120, font_weight: 'bold', font_family: 'noto_sans_thai', scope_franchise: ID.fA });
    expect(await textFor(ID.custB)).toMatchObject({ text_scale_pct: 90, font_weight: 'light', font_family: 'sarabun', scope_franchise: null });
    expect(await errorOf(db, ID.staffA, setText(null, 100))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, setText(ID.fB, 100))).not.toBeNull();
  });

  it('removing a franchise\'s own text hands it back to the platform text, and its colours are not touched', async () => {
    await whiteLabel(ID.fA);
    expect(await errorOf(db, ID.staffA, setText(ID.fA, 125))).toBeNull();
    await db.exec('reset role');
    await db.exec(`select set_config('request.jwt.claim.sub', '${ID.staffA}', false)`);
    expect(await errorOf(db, ID.staffA, `select public.set_appearance('${ID.fA}', '#0B5FA5', '#FFFFFF', '#FFFFFF', '#F5F7F8', '#D8DEE3', '#14202B', '#4A5864')`)).toBeNull();
    expect(await errorOf(db, ID.staffA, `select public.reset_typography('${ID.fA}')`)).toBeNull();
    expect(await textFor(ID.custA)).toMatchObject({ text_scale_pct: 100, scope_franchise: null });
    const colour = await as<{ primary_color: string }>(db, ID.custA, 'select primary_color from public.get_appearance()');
    expect(colour[0]?.primary_color).toBe('#0B5FA5');
  });

  it('a franchise that stops being white-label goes back to the platform text', async () => {
    await whiteLabel(ID.fA);
    expect(await errorOf(db, ID.staffA, setText(ID.fA, 130))).toBeNull();
    await su(`update franchises set plan = 'standard' where id = '${ID.fA}'`);
    expect(await textFor(ID.custA)).toMatchObject({ text_scale_pct: 100, scope_franchise: null });
  });

  it('what the database returns is accepted by the apps\' own checks, for every font and weight', async () => {
    for (const f of FONT_FAMILIES) for (const w of FONT_WEIGHT_STYLES) {
      expect(await errorOf(db, ID.master, setText(null, 110, w, f))).toBeNull();
      const row = (await as<Record<string, unknown>>(db, 'anon', 'select * from public.get_typography()'))[0];
      expect(parseTypography(toTypographyInput(TypographyRowSchema.parse(row)))).toEqual({ textScalePct: 110, weight: w, family: f });
    }
  });

  it('nobody can write the table directly', async () => {
    expect(await errorOf(db, ID.master, "update app_typography set text_scale_pct = 130")).not.toBeNull();
    expect(await errorOf(db, 'anon', "insert into app_typography (franchise_id) values (null)")).not.toBeNull();
  });
});
