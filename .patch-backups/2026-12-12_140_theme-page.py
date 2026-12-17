"""Phase 29D: My settings > Theme page, and the saved theme follows the person to any browser.
- lib/access.ts: new area 'staff' (Master and franchise staff), for pages every staff member has (My settings).
- lib/nav.ts (+ test): 'My settings' group with Theme (/settings/theme), last in the menu, no "Franchise ·" prefix.
- lib/webTheme.ts: applyWebTheme(key, remember) can preview without remembering.
- lib/useWebTheme.ts (new): useSyncWebTheme() reads the saved theme once per signed-in person and puts it in place.
- components/Shell.tsx: runs useSyncWebTheme for staff.
- app/settings/theme/page.tsx (new): theme cards with a small preview (radio group, arrow keys, highlighted border, no check mark),
  live preview on the page, Save theme, Back to default; leaving without saving puts the saved theme back."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("140_theme-page")
p.superseded_if('apps/web/src/app/settings/theme/page.tsx', 'ColourRow', "146")
W = "apps/web/src/"

p.replace_once(W + "lib/access.ts",
"""export type Area = 'master' | 'franchise';

/** Who may open which part of the website. The database enforces the same rules; this only picks pages and hides links. */""",
"""/** master: the Master only. franchise: franchise pages (the Master opens them too). staff: pages every staff member has for themselves (My settings). */
export type Area = 'master' | 'franchise' | 'staff';

/** Who may open which part of the website. The database enforces the same rules; this only picks pages and hides links. */""")

p.replace_once(W + "lib/nav.ts",
"""  { href: '/franchise/safety', label: 'Safety (SOS)', area: 'franchise', group: 'Safety' },
];""",
"""  { href: '/franchise/safety', label: 'Safety (SOS)', area: 'franchise', group: 'Safety' },
  { href: '/settings/theme', label: 'Theme', area: 'staff', group: 'My settings' },
];""")

p.replace_once(W + "lib/nav.test.ts",
"""      'Franchise · My franchise', 'Franchise · Providers', 'Franchise · Look and brand', 'Franchise · Growth', 'Franchise · Safety']);""",
"""      'Franchise · My franchise', 'Franchise · Providers', 'Franchise · Look and brand', 'Franchise · Growth', 'Franchise · Safety', 'My settings']);""")
p.replace_once(W + "lib/nav.test.ts",
"""    expect(groups.map((g) => g.label)).toEqual(['My franchise', 'Providers', 'Look and brand', 'Growth', 'Safety']);
    expect(groups.flatMap((g) => g.items).every((i) => i.area === 'franchise')).toBe(true);""",
"""    expect(groups.map((g) => g.label)).toEqual(['My franchise', 'Providers', 'Look and brand', 'Growth', 'Safety', 'My settings']);
    expect(groups.flatMap((g) => g.items).every((i) => i.area === 'franchise' || i.area === 'staff')).toBe(true);""")
p.replace_once(W + "lib/nav.test.ts",
"""    expect(activeHref('/login')).toBeNull();""",
"""    expect(activeHref('/settings/theme')).toBe('/settings/theme');
    expect(activeHref('/login')).toBeNull();""")

p.replace_once(W + "lib/webTheme.ts",
"""/** Puts a theme in place now (no reload) and remembers it in this browser. */
export const applyWebTheme = (key: WebThemeKey): void => {
  const root = document.documentElement;
  for (const [name, value] of Object.entries(allThemeVars()[key])) root.style.setProperty(name, value);
  root.dataset.webTheme = key;
  try { window.localStorage.setItem(WEB_THEME_STORAGE_KEY, key); } catch { /* storage blocked: the theme still applies for this visit */ }
};""",
"""/** Puts a theme in place now (no reload). remember: also keep it in this browser (false for a preview that is not saved yet). */
export const applyWebTheme = (key: WebThemeKey, remember = true): void => {
  const root = document.documentElement;
  for (const [name, value] of Object.entries(allThemeVars()[key])) root.style.setProperty(name, value);
  root.dataset.webTheme = key;
  if (!remember) return;
  try { window.localStorage.setItem(WEB_THEME_STORAGE_KEY, key); } catch { /* storage blocked: the theme still applies for this visit */ }
};""")

p.create(W + "lib/useWebTheme.ts", r"""'use client';
import { useEffect } from 'react';
import { DEFAULT_WEB_THEME, parseWebTheme } from '@lelelolo/tokens';
import { getClient } from './supabase';
import { applyWebTheme, storedWebTheme } from './webTheme';

/** Whose saved theme is already in place in this tab, so moving between pages does not ask the database again. */
let syncedFor: string | null = null;

/**
 * Puts the signed-in person's saved theme in place (and in this browser's copy), so it follows them to any browser.
 * Never chose a theme: the default, so the previous person's choice on a shared computer does not carry over.
 * If the database cannot be asked (offline, migration missing), the browser copy stays as it is.
 */
export const useSyncWebTheme = (userId: string | null): void => {
  useEffect(() => {
    if (!userId || syncedFor === userId) return undefined;
    const client = getClient();
    if (!client) return undefined;
    let alive = true;
    void client.rpc('get_web_theme').then(({ data, error }) => {
      if (!alive || error) return;
      syncedFor = userId;
      const saved = parseWebTheme(data) ?? DEFAULT_WEB_THEME;
      if (saved !== storedWebTheme() || document.documentElement.dataset.webTheme !== saved) applyWebTheme(saved);
    });
    return () => { alive = false; };
  }, [userId]);
};

/** After a save or reset on the Theme page: what is now in place is the saved choice. */
export const markWebThemeSynced = (userId: string | null): void => { syncedFor = userId; };
""")

S = W + "components/Shell.tsx"
p.replace_once(S,
"""import { useSession } from '../lib/useSession';
""",
"""import { useSession } from '../lib/useSession';
import { useSyncWebTheme } from '../lib/useWebTheme';
""", done_if="import { useSyncWebTheme } from '../lib/useWebTheme';")
p.replace_once(S,
"""  useEffect(() => { if (session.status === 'signed_out') router.replace('/login'); }, [session.status, router]);
""",
"""  useEffect(() => { if (session.status === 'signed_out') router.replace('/login'); }, [session.status, router]);
  const staffId = session.status === 'signed_in' && session.profile && canOpen(session.profile.role, 'staff') ? session.profile.id : null;
  useSyncWebTheme(staffId);
""", done_if='useSyncWebTheme(staffId);')

p.create(W + "app/settings/theme/page.tsx", r"""'use client';
import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { DEFAULT_WEB_THEME, WEB_THEMES, WEB_THEME_SPEC, colors, sizes, spacing, textStyles, parseWebTheme, type WebThemeKey } from '@lelelolo/tokens';
import { Shell } from '../../../components/Shell';
import { Button, Card, Caption, H2, Muted, Notice, Row } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';
import { useSession } from '../../../lib/useSession';
import { allThemeVars, applyWebTheme, storedWebTheme, themeVar } from '../../../lib/webTheme';
import { markWebThemeSynced } from '../../../lib/useWebTheme';

/** A small drawing of one theme: its page, a card and a button, in its own corners, shadow and font. */
const ThemePreview = ({ k }: { k: WebThemeKey }) => {
  const v = allThemeVars()[k];
  return (
    <span aria-hidden style={{ display: 'block', background: v['--lx-page'], padding: spacing.md, borderRadius: v['--lx-card-radius'], border: `${sizes.borderThin}px solid ${colors.border}`, fontFamily: v['--lx-font'] }}>
      <span style={{ background: v['--lx-card'], border: v['--lx-card-border'], boxShadow: v['--lx-card-shadow'], borderRadius: v['--lx-card-radius'], padding: spacing.md, display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
        <span style={{ ...textStyles.h3, fontFamily: 'inherit' }}>Aa ก ข</span>
        <span style={{ ...textStyles.caption, fontFamily: 'inherit' }}>Card text</span>
        <span style={{ ...textStyles.label, fontFamily: 'inherit', alignSelf: 'flex-start', background: colors.primary, color: colors.primaryText, borderRadius: v['--lx-control-radius'], padding: `${spacing.xs}px ${spacing.md}px` }}>Button</span>
      </span>
    </span>
  );
};

/** My settings > Theme: how this website looks for the signed-in person. Saved to their account; nobody else is affected. */
export default function ThemeSettings() {
  const client = getClient();
  const session = useSession();
  const userId = session.status === 'signed_in' ? session.profile?.id ?? null : null;
  const { busy, message, run } = useAction();
  const saved = useLoad<string | null>(async () => (client ? client.rpc('get_web_theme') : { data: null, error: { message: 'not connected' } }), userId !== null, userId);
  const savedKey: WebThemeKey | null = parseWebTheme(saved.data);
  const [picked, setPicked] = useState<WebThemeKey>(DEFAULT_WEB_THEME);
  const touched = useRef(false);
  const refs = useRef<(HTMLButtonElement | null)[]>([]);

  // Start from what is on screen (the browser copy), then from the account once it answers, unless the person already picked one.
  useEffect(() => { if (!touched.current) setPicked(storedWebTheme()); }, []);
  useEffect(() => { if (!saved.loading && !saved.error && !touched.current) setPicked(savedKey ?? DEFAULT_WEB_THEME); }, [saved.loading, saved.error, savedKey]);
  // Leaving the page without saving: put back the theme this browser remembers (the saved one).
  useEffect(() => () => { applyWebTheme(storedWebTheme(), false); }, []);

  const pick = (k: WebThemeKey, focus = false) => {
    touched.current = true;
    setPicked(k);
    applyWebTheme(k, false); // preview on this page only
    if (focus) refs.current[WEB_THEMES.indexOf(k)]?.focus();
  };
  const onKey = (e: KeyboardEvent<HTMLButtonElement>, i: number) => {
    const last = WEB_THEMES.length - 1;
    const forward = e.key === 'ArrowRight' || e.key === 'ArrowDown';
    const back = e.key === 'ArrowLeft' || e.key === 'ArrowUp';
    if (!forward && !back) return;
    e.preventDefault();
    const next = WEB_THEMES[forward ? (i === last ? 0 : i + 1) : (i === 0 ? last : i - 1)];
    if (next) pick(next, true);
  };

  const current = savedKey ?? DEFAULT_WEB_THEME;
  const save = () => run(async () => (client ? client.rpc('set_web_theme', { p_theme: picked }) : { error: { message: 'not connected' } }),
    `Theme saved: ${WEB_THEME_SPEC[picked].label}. It follows you to any browser you sign in on.`,
    async () => { applyWebTheme(picked); markWebThemeSynced(userId); touched.current = false; await saved.reload(); });
  const reset = () => run(async () => (client ? client.rpc('reset_web_theme') : { error: { message: 'not connected' } }),
    `Back to the default theme (${WEB_THEME_SPEC[DEFAULT_WEB_THEME].label}).`,
    async () => { applyWebTheme(DEFAULT_WEB_THEME); markWebThemeSynced(userId); touched.current = false; setPicked(DEFAULT_WEB_THEME); await saved.reload(); });

  return (
    <Shell area="staff" title="Theme">
      <Card>
        <H2>Website theme</H2>
        <Muted>Changes how this website looks for you only. Other staff, customers and providers are not affected, and the apps keep their own look. The brand colour always comes from Appearance.</Muted>
        {saved.error ? <Notice kind="error">{saved.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <div role="radiogroup" aria-label="Website theme" style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.lg }}>
          {WEB_THEMES.map((k, i) => {
            const on = k === picked;
            return (
              <button
                key={k} ref={(el) => { refs.current[i] = el; }} type="button" role="radio" aria-checked={on} tabIndex={on ? 0 : -1}
                onClick={() => pick(k)} onKeyDown={(e) => onKey(e, i)}
                style={{
                  flex: '1 1 0', minWidth: sizes.phonePreview - spacing.xxl, maxWidth: sizes.phonePreview + spacing.xxl, textAlign: 'left', cursor: 'pointer', fontFamily: 'inherit',
                  display: 'flex', flexDirection: 'column', gap: spacing.sm, padding: spacing.md, background: themeVar.card, borderRadius: themeVar.cardRadius,
                  // The picked theme is shown by a thick brand-colour edge (project rule: no check marks); the others keep a thin line in the same space.
                  border: on ? `${sizes.borderThick}px solid ${colors.primary}` : `${sizes.borderThick}px solid ${colors.border}`,
                }}
              >
                <ThemePreview k={k} />
                <span style={{ ...textStyles.h3 }}>{WEB_THEME_SPEC[k].label}{k === DEFAULT_WEB_THEME ? ' (default)' : ''}</span>
                <Caption>{WEB_THEME_SPEC[k].description}</Caption>
                {saved.loading || saved.error ? null : k === savedKey ? <Caption>Saved for you</Caption> : savedKey === null && k === DEFAULT_WEB_THEME ? <Caption>In use (nothing saved yet)</Caption> : null}
              </button>
            );
          })}
        </div>
        <Muted>Click a theme to see it on this page. It is kept only after you press Save theme.</Muted>
        <Row>
          <Button label="Save theme" disabled={busy || saved.loading || picked === current && savedKey !== null} onClick={() => { void save(); }} />
          <Button label="Back to default" variant="secondary" disabled={busy || saved.loading || savedKey === null} onClick={() => { void reset(); }} />
        </Row>
      </Card>
    </Shell>
  );
}
""")

p.apply()
