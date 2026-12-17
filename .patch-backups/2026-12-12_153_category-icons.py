"""Category icons chosen by the admin. Categories get an optional `icon` (an Ionicons name, the same icon set both apps already use).
The Categories page gets an Icon column and a picker of every Expo icon (search by name). The customer app uses the saved icon first and falls
back to the name-based guess when none is saved. Needs migration 0043 on the database BEFORE the new customer app build runs."""
import json
import shutil
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("153_category-icons")
p.superseded_if('apps/web/src/app/admin/categories/page.tsx', 'Group of ${c.name}', "158")

# 1. Database ----------------------------------------------------------------------------------------------------
p.create("supabase/migrations/0043_category_icon.sql", """-- The admin can choose an icon for a category. It is an Ionicons name (the icon set both apps use); empty = the apps guess from the category name.
alter table categories add column icon text check (icon is null or icon ~ '^[a-z0-9-]{2,40}$');
grant select (icon) on categories to anon, authenticated;
""")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0042_pin_web_colours_search_path.sql'));\n",
               "  await db.exec(migration('0042_pin_web_colours_search_path.sql'));\n  await db.exec(migration('0043_category_icon.sql'));\n", done_if="0043_category_icon.sql")
p.create("packages/db-tests/src/categoryIcon.test.ts", """import { describe, expect, it, beforeAll } from 'vitest';
import { ID, as, errorOf, makeDb } from './harness';

let db: Awaited<ReturnType<typeof makeDb>>;
beforeAll(async () => { db = await makeDb(); });

describe('category icon', () => {
  it('the Master can set and clear an icon name; anyone can read it', async () => {
    const cat = (await as<{ id: string }>(db, ID.master, 'select id from categories limit 1'))[0]!.id;
    await as(db, ID.master, `update categories set icon = 'sparkles-outline' where id = '${cat}'`);
    expect((await as<{ icon: string | null }>(db, ID.custA, `select icon from categories where id = '${cat}'`))[0]!.icon).toBe('sparkles-outline');
    await as(db, ID.master, `update categories set icon = null where id = '${cat}'`);
    expect((await as<{ icon: string | null }>(db, ID.custA, `select icon from categories where id = '${cat}'`))[0]!.icon).toBeNull();
  });
  it('refuses a name that is not a plain icon name', async () => {
    const cat = (await as<{ id: string }>(db, ID.master, 'select id from categories limit 1'))[0]!.id;
    expect(await errorOf(db, ID.master, `update categories set icon = 'Not An Icon!' where id = '${cat}'`)).toContain('check');
  });
  it('a provider cannot change a category icon', async () => {
    const cat = (await as<{ id: string }>(db, ID.master, 'select id from categories limit 1'))[0]!.id;
    await as(db, ID.vendorA, `update categories set icon = 'flash-outline' where id = '${cat}'`);
    expect((await as<{ icon: string | null }>(db, ID.master, `select icon from categories where id = '${cat}'`))[0]!.icon).toBeNull();
  });
});
""")

# 2. Web: the icon font and its names -------------------------------------------------------------------------------
src = ROOT / "node_modules/@expo/vector-icons/build/vendor/react-native-vector-icons"
glyphs = json.loads((src / "glyphmaps/Ionicons.json").read_text())
body = ",\n".join(f"  '{k}': {v}" for k, v in sorted(glyphs.items()))
p.create("apps/web/src/lib/ionicons.generated.ts", "// Generated from @expo/vector-icons (Ionicons glyph map): icon name -> character code. Same icon set as the apps. Do not edit by hand.\nexport const IONICON_CODES: Readonly<Record<string, number>> = {\n" + body + ",\n};\n")
font_to = ROOT / "apps/web/public/fonts/Ionicons.ttf"

p.create("apps/web/src/components/IonIcon.tsx", """'use client';
import type { CSSProperties } from 'react';
import { IONICON_CODES } from '../lib/ionicons.generated';

/** True when the name is a real Expo (Ionicons) icon. */
export const isIonIcon = (name: string): boolean => Object.prototype.hasOwnProperty.call(IONICON_CODES, name);

/** Loads the Ionicons font (the same file the apps draw with). Render once on a page that shows icons. */
export const IonFontFace = () => (
  <style>{"@font-face{font-family:'IoniconsWeb';src:url('/fonts/Ionicons.ttf') format('truetype');font-display:block}"}</style>
);

/** One icon, drawn from the font. Decorative: the name next to it carries the meaning. */
export const IonIcon = ({ name, size = 22, color, style }: { name: string; size?: number; color?: string; style?: CSSProperties }) => {
  const code = IONICON_CODES[name];
  if (code === undefined) return null;
  return <span aria-hidden style={{ fontFamily: 'IoniconsWeb', fontSize: size, lineHeight: 1, color, fontStyle: 'normal', fontWeight: 'normal', display: 'inline-block', ...style }}>{String.fromCodePoint(code)}</span>;
};
""")

p.create("apps/web/src/components/IconPicker.tsx", """'use client';
import { useMemo, useState } from 'react';
import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { IONICON_CODES } from '../lib/ionicons.generated';
import { themeVar } from '../lib/webTheme';
import { IonIcon } from './IonIcon';
import { Button, Field, Muted } from './ui';

const SHOWN = 96;
const ALL_NAMES = Object.keys(IONICON_CODES);
// Before anything is typed, show the thin-line icons (the look the apps use); typing searches every name.
const OUTLINE = ALL_NAMES.filter((n) => n.endsWith('-outline'));

/** Pick one icon of the Expo icon set by name. `value` null = automatic (the apps guess from the category name). */
export const IconPicker = ({ value, onPick, disabled }: { value: string | null; onPick: (name: string | null) => void; disabled?: boolean }) => {
  const [q, setQ] = useState('');
  const found = useMemo(() => {
    const term = q.trim().toLowerCase();
    return term === '' ? OUTLINE : ALL_NAMES.filter((n) => n.includes(term));
  }, [q]);
  const shown = found.slice(0, SHOWN);
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
      <Field label="Search icons (English, for example: water, car, heart)" value={q} onChange={setQ} maxLength={40} />
      <div role="group" aria-label="Icons" style={{ display: 'grid', gridTemplateColumns: `repeat(auto-fill, minmax(${minHitArea * 2}px, 1fr))`, gap: spacing.sm }}>
        {shown.map((n) => {
          const on = n === value;
          return (
            <button key={n} type="button" title={n} aria-label={n} aria-pressed={on} disabled={disabled} onClick={() => onPick(n)}
              style={{ minHeight: minHitArea * 1.5, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: spacing.xs, padding: spacing.xs, cursor: 'pointer',
                borderRadius: radius.md, border: `${sizes.borderThin}px solid ${on ? colors.primary : themeVar.line}`, background: on ? colors.primarySoft : themeVar.card, color: themeVar.text }}>
              <IonIcon name={n} size={24} color={on ? colors.primaryInk : themeVar.text} />
              <span style={{ ...textStyles.caption, color: themeVar.muted, maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{n}</span>
            </button>
          );
        })}
      </div>
      <Muted>{found.length === 0 ? 'No icon has that name.' : found.length > SHOWN ? `Showing ${SHOWN} of ${found.length} icons. Type to narrow the list.` : `${found.length} icons.`}</Muted>
      <div><Button label="Use automatic icon" variant="secondary" onClick={() => onPick(null)} disabled={disabled || value === null} /></div>
    </div>
  );
};
""")

# 3. Web: the Categories page -------------------------------------------------------------------------------------------
C = "apps/web/src/app/admin/categories/page.tsx"
p.replace_once(C, "import { Area, Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';\n",
 "import { Area, Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from '../../../components/ui';\nimport { IconPicker } from '../../../components/IconPicker';\nimport { IonFontFace, IonIcon } from '../../../components/IonIcon';\n", done_if="import { IconPicker }")
p.replace_once(C, "privacy_level: PrivacyL", "icon: string | null; privacy_level: PrivacyL", done_if="icon: string | null; privacy_level")
p.replace_once(C, "select('id, group_name, name, instant_request, active, required_documents", "select('id, group_name, name, icon, instant_request, active, required_documents", done_if="name, icon, instant_request")
p.replace_once(C, "  const [pick, setPick] = useState('');\n", "  const [pick, setPick] = useState('');\n  const [iconPick, setIconPick] = useState('');\n", done_if="const [iconPick")
p.replace_once(C, "  const chosen = (data ?? []).find((c) => c.id === pick) ?? null;\n",
 "  const chosen = (data ?? []).find((c) => c.id === pick) ?? null;\n  const iconCategory = (data ?? []).find((c) => c.id === iconPick) ?? null;\n  const setIcon = (icon: string | null) => (iconCategory ? run(async () => (client ? client.from('categories').update({ icon }).eq('id', iconCategory.id) : { error: { message: 'not connected' } }), 'Icon saved', reload) : Promise.resolve(false));\n", done_if="const setIcon")
p.replace_once(C, "    <Shell area=\"master\" title=\"Categories\">\n", "    <Shell area=\"master\" title=\"Categories\">\n      <IonFontFace />\n", done_if="<IonFontFace />")
p.replace_once(C, "head={['Group', 'Category', 'Request now', 'Visible']}", "head={['Group', 'Category', 'Icon', 'Request now', 'Visible']}", done_if="'Category', 'Icon'")
p.replace_once(C, "            c.group_name, c.name,\n", "            c.group_name, c.name,\n            c.icon ? <span key={`c${c.id}`} style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}><IonIcon name={c.icon} size={22} />{c.icon}</span> : 'Automatic',\n", done_if="'Automatic',")
p.replace_once(C, "      <Card title=\"Verification rules\">\n",
"""      <Card title="Category icon">
        <Muted>The icon shown for this category in the customer app. Pick from the Expo icon set (Ionicons). With "automatic" the app guesses an icon from the category name. A new icon shows in the app the next time it loads the list.</Muted>
        <Select label="Category" value={iconPick} onChange={setIconPick} options={[{ value: '', label: 'Choose a category' }, ...(data ?? []).map((c) => ({ value: c.id, label: `${c.group_name} · ${c.name}` }))]} />
        {iconCategory ? (
          <>
            <Muted>{iconCategory.icon ? `Current icon: ${iconCategory.icon}` : 'Current icon: automatic'}</Muted>
            <IconPicker value={iconCategory.icon} onPick={(n) => { void setIcon(n); }} disabled={busy} />
          </>
        ) : null}
      </Card>

      <Card title="Verification rules">
""", done_if="<Card title=\"Category icon\">")

# 4. Apps -----------------------------------------------------------------------------------------------------------------
p.replace_once("packages/types/src/seed.ts", "export type CategoryInfo = { id: string; name: string; instant?: boolean };", "export type CategoryInfo = { id: string; name: string; instant?: boolean; icon?: string | null };", done_if="instant?: boolean; icon?")
p.replace_once("packages/discovery/src/rows.ts", "export const CategoryRowSchema = z.object({ id: z.string().uuid(), name: z.string() });", "export const CategoryRowSchema = z.object({ id: z.string().uuid(), name: z.string(), icon: z.string().nullish() });", done_if="icon: z.string().nullish()")
p.replace_once("apps/customer/src/data/useCatalog.ts", "client.from('categories').select('id, name').order('name'),", "client.from('categories').select('id, name, icon').order('name'),", done_if="select('id, name, icon')")
K = "apps/customer/src/home/categoryIcon.ts"
p.replace_once(K, "import type { IconName } from '@lelelolo/ui';", "import { isIconName, type IconName } from '@lelelolo/ui';", done_if="isIconName, type IconName")
p.replace_once(K, "export const categoryIcon = (name: string): IconName => RULES.find(([re]) => re.test(name))?.[1] ?? 'hammer-outline';",
"""/** The icon the admin chose (when it is a real icon), otherwise a guess from the name. */
export const categoryIcon = (name: string, chosen?: string | null): IconName => (chosen && isIconName(chosen) ? chosen : RULES.find(([re]) => re.test(name))?.[1] ?? 'hammer-outline');""", done_if="chosen?: string | null")
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "icon={categoryIcon(c.name)}", "icon={categoryIcon(c.name, c.icon)}", done_if="categoryIcon(c.name, c.icon)")
p.replace_once(W, "categoryName: (id: string) => string; openShop", "categoryName: (id: string) => string; categoryIconName: (id: string) => ReturnType<typeof categoryIcon>; openShop", done_if="categoryIconName: (id")
p.replace_once(W, "  const names = useMemo(() => new Map(catalog.categories.map((c) => [c.id, c.name])), [catalog.categories]);\n",
 "  const names = useMemo(() => new Map(catalog.categories.map((c) => [c.id, c.name])), [catalog.categories]);\n  const icons = useMemo(() => new Map(catalog.categories.map((c) => [c.id, categoryIcon(c.name, c.icon)])), [catalog.categories]);\n", done_if="const icons = useMemo")
p.replace_once(W, "    categoryName: (id) => names.get(id) ?? '',\n", "    categoryName: (id) => names.get(id) ?? '',\n    categoryIconName: (id) => icons.get(id) ?? categoryIcon(''),\n", done_if="categoryIconName: (id) =>")
p.replace_once(W, "const NearbyCard = ({ vendor, categoryName, photoUrl, onPress }: { vendor: SearchResult; categoryName: string; photoUrl",
                  "const NearbyCard = ({ vendor, categoryName, iconName, photoUrl, onPress }: { vendor: SearchResult; categoryName: string; iconName: ReturnType<typeof categoryIcon>; photoUrl", done_if="iconName, photoUrl, onPress")
p.replace_once(W, "<AppIcon name={categoryIcon(categoryName)} size={sizes.tileIcon}", "<AppIcon name={iconName} size={sizes.tileIcon}", done_if="<AppIcon name={iconName}")
p.replace_once(W, "categoryName={data.categoryName(v.categoryId)} photoUrl=", "categoryName={data.categoryName(v.categoryId)} iconName={data.categoryIconName(v.categoryId)} photoUrl=", done_if="iconName={data.categoryIconName")

if not font_to.exists():
    font_to.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / "Fonts/Ionicons.ttf", font_to)
    print("copied the Ionicons font to apps/web/public/fonts/Ionicons.ttf")
p.apply()
