import { beforeEach, describe, expect, it } from 'vitest';
import type { PGlite } from '@electric-sql/pglite';
import { contrastRatio, defaultPalette, type Palette } from '@lelelolo/tokens';
import { CUSTOMER_WIDGETS, VENDOR_WIDGETS } from '@lelelolo/types';
import { ID, as, errorOf, makeDb } from './harness';

let db: PGlite;
const su = async (sql: string) => { await db.exec(`reset role; select set_config('request.jwt.claim.sub', '', false)`); await db.exec(sql); };
const lit = (v: string | null) => (v === null ? 'null' : `'${v}'`);
const setColours = (franchise: string | null, p: Palette = { ...defaultPalette }) =>
  `select public.set_appearance(${lit(franchise)}, '${p.primary}', '${p.primaryText}', '${p.background}', '${p.surface}', '${p.border}', '${p.text}', '${p.textMuted}')`;
type Row = { primary_color: string; scope_franchise: string | null };
const colourFor = async (who: string): Promise<Row | undefined> => (await as<Row>(db, who, 'select primary_color, scope_franchise from public.get_appearance()'))[0];
const NAVY = { ...defaultPalette, primary: '#0B5FA5' };
const GREEN = { ...defaultPalette, primary: '#0E7A3E' };
const whiteLabel = (id: string) => su(`update franchises set plan = 'white_label' where id = '${id}'`);

beforeEach(async () => { db = await makeDb(); });

describe('app colours', () => {
  it('the platform default is stored and equals packages/tokens', async () => {
    const row = (await as<Record<string, unknown>>(db, 'anon', 'select * from public.get_appearance()'))[0];
    expect(row).toEqual({
      primary_color: defaultPalette.primary, primary_text: defaultPalette.primaryText, background: defaultPalette.background, surface: defaultPalette.surface,
      border: defaultPalette.border, text_color: defaultPalette.text, text_muted: defaultPalette.textMuted, scope_franchise: null,
    });
  });

  it('only the Master changes the platform colours', async () => {
    expect(await errorOf(db, ID.staffA, setColours(null, NAVY))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, setColours(null, NAVY))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.custA, setColours(null, NAVY))).toMatch(/not allowed/);
    expect(await errorOf(db, 'anon', setColours(null, NAVY))).not.toBeNull();
    expect(await errorOf(db, ID.master, setColours(null, NAVY))).toBeNull();
    expect((await colourFor(ID.custA))?.primary_color).toBe('#0B5FA5');
    expect((await colourFor('anon'))?.primary_color).toBe('#0B5FA5');
    expect(await errorOf(db, ID.master, 'select public.reset_appearance(null)')).toBeNull();
    expect((await colourFor('anon'))?.primary_color).toBe(defaultPalette.primary);
  });

  it('cleans lower-case input; refuses bad hex and colours that make text hard to read', async () => {
    expect(await errorOf(db, ID.master, setColours(null, { ...defaultPalette, primary: '#0b5fa5' }))).toBeNull();
    expect((await colourFor('anon'))?.primary_color).toBe('#0B5FA5');
    expect(await errorOf(db, ID.master, setColours(null, { ...defaultPalette, primary: '#12' }))).toMatch(/hex value/);
    expect(await errorOf(db, ID.master, setColours(null, { ...defaultPalette, text: '#FFFFFF' }))).toMatch(/text on background/);
    expect(await errorOf(db, ID.master, setColours(null, { ...defaultPalette, textMuted: '#AAB2B9' }))).toMatch(/muted text/);
    expect(await errorOf(db, ID.master, setColours(null, { ...defaultPalette, primary: '#1494B8', primaryText: '#7FD3EA' }))).toMatch(/button text on primary/);
    expect(await errorOf(db, ID.master, setColours(null, { ...defaultPalette, primary: '#E6F7FB', primaryText: '#1C2329' }))).toMatch(/primary on background/);
  });

  it('the table refuses direct writes from the apps, and even the owner cannot store unreadable colours', async () => {
    expect(await errorOf(db, ID.master, `update app_appearance set primary_color = '#000000'`)).not.toBeNull();
    expect(await errorOf(db, ID.master, `insert into app_appearance (franchise_id, primary_color, primary_text, background, surface, border, text_color, text_muted) values ('${ID.fA}','#1494B8','#FFFFFF','#FFFFFF','#F4F6F7','#E1E6EA','#1C2329','#5C6873')`)).not.toBeNull();
    await expect(su(`update app_appearance set text_color = '#FFFFFF' where franchise_id is null`)).rejects.toThrow(/app_appearance_readable/);
    await expect(su(`update app_appearance set primary_color = 'blue' where franchise_id is null`)).rejects.toThrow(/app_appearance_readable/);
  });

  it('a standard franchise uses the platform colours; a white-label one can have its own, seen only in its area', async () => {
    expect(await errorOf(db, ID.staffA, setColours(ID.fA, GREEN))).toMatch(/only white-label/);
    await whiteLabel(ID.fA);
    expect(await errorOf(db, ID.staffA, setColours(ID.fB, GREEN))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.vendorA, setColours(ID.fA, GREEN))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.staffA, setColours(ID.fA, GREEN))).toBeNull();
    expect(await colourFor(ID.custA)).toEqual({ primary_color: '#0E7A3E', scope_franchise: ID.fA });
    expect(await colourFor(ID.vendorA)).toEqual({ primary_color: '#0E7A3E', scope_franchise: ID.fA });
    expect(await colourFor(ID.custB)).toEqual({ primary_color: defaultPalette.primary, scope_franchise: null });
    expect(await colourFor('anon')).toEqual({ primary_color: defaultPalette.primary, scope_franchise: null });
    // Back to standard: the stored colours stay but are no longer used.
    await su(`update franchises set plan = 'standard' where id = '${ID.fA}'`);
    expect((await colourFor(ID.custA))?.primary_color).toBe(defaultPalette.primary);
    await whiteLabel(ID.fA);
    expect(await errorOf(db, ID.staffA, `select public.reset_appearance('${ID.fA}')`)).toBeNull();
    expect((await colourFor(ID.custA))?.primary_color).toBe(defaultPalette.primary);
  });

  it('the database works out contrast the same way as packages/tokens', async () => {
    const pairs: ReadonlyArray<readonly [string, string]> = [['#1494B8', '#FFFFFF'], ['#1C2329', '#F4F6F7'], ['#000000', '#FFFFFF'], ['#5C6873', '#FFFFFF'], ['#0E7A3E', '#123456']];
    for (const [a, b] of pairs) {
      const r = (await db.query<{ r: number }>(`select app.contrast_ratio('${a}', '${b}') as r`)).rows[0];
      expect(r?.r, `${a} on ${b}`).toBeCloseTo(contrastRatio(a, b), 9);
    }
  });
});

type W = { widget_key: string; enabled: boolean; sort_order: number; from_franchise: boolean };
const widgets = (who: string, app: 'customer' | 'vendor') => as<W>(db, who, `select * from public.get_home_widgets('${app}')`);
const arr = (xs: readonly (string | boolean)[]) => `array[${xs.map((x) => (typeof x === 'string' ? `'${x}'` : String(x))).join(',')}]`;
const setWidgets = (franchise: string | null, app: string, keys: readonly string[], on: readonly boolean[]) =>
  `select public.set_home_widgets('${app}', ${lit(franchise)}, ${arr(keys)}::text[], ${arr(on)}::boolean[])`;

describe('home widgets', () => {
  it('defaults list every widget the apps know, in the same order, all on', async () => {
    expect((await widgets('anon', 'customer')).map((w) => w.widget_key)).toEqual([...CUSTOMER_WIDGETS]);
    expect((await widgets('anon', 'vendor')).map((w) => w.widget_key)).toEqual([...VENDOR_WIDGETS]);
    expect((await widgets('anon', 'customer')).every((w) => w.enabled && !w.from_franchise)).toBe(true);
  });

  it('the Master reorders and switches widgets for everyone', async () => {
    const keys = [...CUSTOMER_WIDGETS].reverse();
    const on = keys.map((k) => k !== 'nearby');
    expect(await errorOf(db, ID.staffA, setWidgets(null, 'customer', keys, on))).toMatch(/not allowed/);
    expect(await errorOf(db, ID.master, setWidgets(null, 'customer', keys, on))).toBeNull();
    const seen = await widgets(ID.custA, 'customer');
    expect(seen.map((w) => w.widget_key)).toEqual(keys);
    expect(seen.find((w) => w.widget_key === 'nearby')?.enabled).toBe(false);
    expect(await errorOf(db, ID.master, `select public.reset_home_widgets('customer', null)`)).toBeNull();
    expect((await widgets(ID.custA, 'customer')).map((w) => w.widget_key)).toEqual([...CUSTOMER_WIDGETS]);
  });

  it('refuses incomplete, repeated, unknown or mismatched lists', async () => {
    const keys = [...VENDOR_WIDGETS];
    const on = keys.map(() => true);
    expect(await errorOf(db, ID.master, setWidgets(null, 'vendor', keys.slice(1), on.slice(1)))).toMatch(/every widget once/);
    expect(await errorOf(db, ID.master, setWidgets(null, 'vendor', [...keys.slice(1), 'today', 'today'], [...on, true]))).toMatch(/listed twice/);
    expect(await errorOf(db, ID.master, setWidgets(null, 'vendor', [...keys.slice(1), 'services'], on))).toMatch(/unknown widget/);
    expect(await errorOf(db, ID.master, setWidgets(null, 'vendor', keys, on.slice(1)))).toMatch(/one switch/);
    expect(await errorOf(db, ID.master, setWidgets(null, 'driver', keys, on))).toMatch(/unknown app/);
    expect(await errorOf(db, ID.master, `insert into home_widgets (app, widget_key, enabled, sort_order) values ('vendor', 'today', true, 1)`)).not.toBeNull();
  });

  it('a white-label franchise can have its own list; other franchises keep the platform list', async () => {
    const keys = [...VENDOR_WIDGETS].reverse();
    const on = keys.map(() => true);
    expect(await errorOf(db, ID.staffA, setWidgets(ID.fA, 'vendor', keys, on))).toMatch(/only white-label/);
    await whiteLabel(ID.fA);
    expect(await errorOf(db, ID.staffA, setWidgets(ID.fA, 'vendor', keys, on))).toBeNull();
    const a = await widgets(ID.vendorA, 'vendor');
    expect(a.map((w) => w.widget_key)).toEqual(keys);
    expect(a.every((w) => w.from_franchise)).toBe(true);
    expect((await widgets(ID.vendorB, 'vendor')).map((w) => w.widget_key)).toEqual([...VENDOR_WIDGETS]);
    expect(await errorOf(db, ID.staffA, `select public.reset_home_widgets('vendor', '${ID.fA}')`)).toBeNull();
    expect((await widgets(ID.vendorA, 'vendor')).map((w) => w.widget_key)).toEqual([...VENDOR_WIDGETS]);
  });
});

type Inbox = { conversation_id: string; other_name: string | null; last_body: string | null; unread: number };
const inbox = (who: string) => as<Inbox>(db, who, 'select conversation_id, other_name, last_body, unread from public.my_inbox()');

describe('messages inbox', () => {
  it('shows each person their own chats with the shop name or first name, the last message and unread count', async () => {
    await su(`insert into messages (conversation_id, sender_id, body, created_at) values ('${ID.conv}','${ID.vendorA}','On my way', now() + interval '1 minute')`);
    expect(await inbox(ID.custA)).toEqual([{ conversation_id: ID.conv, other_name: 'Shop A', last_body: 'On my way', unread: 1 }]);
    expect(await inbox(ID.vendorA)).toEqual([{ conversation_id: ID.conv, other_name: 'Cust', last_body: 'On my way', unread: 1 }]);
    expect(await inbox(ID.custB)).toEqual([]);
    expect(await errorOf(db, 'anon', 'select * from public.my_inbox()')).not.toBeNull();
    await su(`update conversation_members set last_read_at = now() + interval '2 minutes' where user_id = '${ID.custA}'`);
    expect((await inbox(ID.custA))[0]?.unread).toBe(0);
  });
});
