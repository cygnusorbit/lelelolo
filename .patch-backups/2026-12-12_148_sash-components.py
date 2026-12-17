"""Phase 29F-3: Sash-style shared pieces. Card gets an optional title (a header row with a line in Sash), card padding, table header/cell sizes come
from the theme; new StatGrid/StatCard and Badge in ui.tsx; the dashboard numbers use them. Grab keeps its look (same paddings and no header line)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("148_sash-components")
T = "packages/tokens/src/webThemes.ts"
# frame sizes for the new parts
p.replace_once(T, "  readonly titleSize: number | null;\n  readonly titleWeight: number | null;\n};",
"""  readonly titleSize: number | null;
  readonly titleWeight: number | null;
  /** Inside a card: padding around the content, the header row (title) padding and whether the header has a line under it. */
  readonly cardPad: number;
  readonly cardHeadPad: string;
  readonly cardHeadLine: boolean;
  /** Card title size and weight; null = the app's h2 style. */
  readonly cardTitleSize: number | null;
  readonly cardTitleWeight: number | null;
  /** Tables: header cells in capitals, and the padding of a cell. */
  readonly tableUpper: boolean;
  readonly cellPad: number;
};""", done_if="cardHeadPad: string")
p.replace_once(T, "contentPad: 24, titleSize: null, titleWeight: null },",
 "contentPad: 24, titleSize: null, titleWeight: null,\n      cardPad: 16, cardHeadPad: '16px 16px 0', cardHeadLine: false, cardTitleSize: null, cardTitleWeight: null, tableUpper: false, cellPad: 8 },", done_if="cardHeadPad: '16px 16px 0'")
p.replace_once(T, "contentPad: 32, titleSize: 20, titleWeight: 500 },",
 "contentPad: 32, titleSize: 20, titleWeight: 500,\n      cardPad: 25, cardHeadPad: '19px 24px', cardHeadLine: true, cardTitleSize: 16, cardTitleWeight: 500, tableUpper: true, cellPad: 16 },", done_if="cardHeadPad: '19px 24px'")
p.replace_once(T, "'--lx-title-size', '--lx-title-weight',\n]",
 "'--lx-title-size', '--lx-title-weight',\n  '--lx-card-pad', '--lx-card-head-pad', '--lx-card-head-line', '--lx-card-title-size', '--lx-card-title-weight', '--lx-th-transform', '--lx-th-colour', '--lx-cell-pad',\n]", done_if="'--lx-card-head-pad', '--lx-card-head-line'")
p.replace_once(T, "    '--lx-title-weight': String(f.titleWeight ?? textStyles.h1.fontWeight),\n",
"""    '--lx-title-weight': String(f.titleWeight ?? textStyles.h1.fontWeight),
    '--lx-card-pad': `${f.cardPad}px`,
    '--lx-card-head-pad': f.cardHeadPad,
    '--lx-card-head-line': f.cardHeadLine ? `1px solid ${c.line}` : 'none',
    '--lx-card-title-size': `${f.cardTitleSize ?? textStyles.h2.fontSize}px`,
    '--lx-card-title-weight': String(f.cardTitleWeight ?? textStyles.h2.fontWeight),
    '--lx-th-transform': f.tableUpper ? 'uppercase' : 'none',
    '--lx-th-colour': f.tableUpper ? c.text : c.muted,
    '--lx-cell-pad': `${f.cellPad}px`,
""", done_if="'--lx-th-colour': f.tableUpper")
W = "apps/web/src/lib/webTheme.ts"
p.replace_once(W, "titleSize: v('--lx-title-size'), titleWeight: v('--lx-title-weight'),",
"""titleSize: v('--lx-title-size'), titleWeight: v('--lx-title-weight'),
  cardPad: v('--lx-card-pad'), cardHeadPad: v('--lx-card-head-pad'), cardHeadLine: v('--lx-card-head-line'), cardTitleSize: v('--lx-card-title-size'),
  cardTitleWeight: v('--lx-card-title-weight'), thTransform: v('--lx-th-transform'), thColour: v('--lx-th-colour'), cellPad: v('--lx-cell-pad'),""", done_if="cardHeadPad: v(")
TT = "packages/tokens/src/webThemes.test.ts"
p.replace_once(TT, "    expect([g['--lx-topbar-display'], g['--lx-topbar-height']]).toEqual(['none', '0px']);\n  });",
"""    expect([g['--lx-topbar-display'], g['--lx-topbar-height']]).toEqual(['none', '0px']);
  });
  it('Sash cards have a header row with a line, 25 px padding, and capital table headings; Grab cards keep a plain look', () => {
    const s = webThemeVars('sash', defaultPalette, radius);
    expect([s['--lx-card-pad'], s['--lx-card-head-line'], s['--lx-card-title-size'], s['--lx-th-transform'], s['--lx-cell-pad']]).toEqual(['25px', '1px solid #E9EDF4', '16px', 'uppercase', '16px']);
    const g = webThemeVars('grab', defaultPalette, radius);
    expect([g['--lx-card-pad'], g['--lx-card-head-line'], g['--lx-th-transform'], g['--lx-cell-pad']]).toEqual(['16px', 'none', 'none', '8px']);
  });""", done_if="Sash cards have a header row")

U = "apps/web/src/components/ui.tsx"
p.replace_once(U, "export const Card = ({ children }: { children: ReactNode }) => (\n  <section style={{ background: themeVar.card, border: themeVar.cardBorder, boxShadow: themeVar.cardShadow, borderRadius: themeVar.cardRadius, padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</section>\n);",
"""/** A box. With a title it gets a header row (a line under it in Sash); the content sits in the body below. */
export const Card = ({ children, title }: { children: ReactNode; title?: ReactNode }) => (
  <section style={{ background: themeVar.card, border: themeVar.cardBorder, boxShadow: themeVar.cardShadow, borderRadius: themeVar.cardRadius, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
    {title ? (
      <header style={{ padding: themeVar.cardHeadPad, borderBottom: themeVar.cardHeadLine }}>
        <h2 style={{ ...textStyles.h2, fontSize: themeVar.cardTitleSize, fontWeight: themeVar.cardTitleWeight, color: themeVar.text, margin: 0 }}>{title}</h2>
      </header>
    ) : null}
    <div style={{ padding: themeVar.cardPad, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</div>
  </section>
);

export type Tone = 'success' | 'danger' | 'warning' | 'info' | 'muted';
const toneColour: Record<Tone, string> = { success: themeVar.success, danger: themeVar.danger, warning: themeVar.warning, info: themeVar.info, muted: themeVar.muted };

/** A small status label: the tone colour on a tint of itself (a see-through layer, so it works in every browser). */
export const Badge = ({ tone = 'muted', children }: { tone?: Tone; children: ReactNode }) => (
  <span style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', padding: `${spacing.xs}px ${spacing.md}px`, borderRadius: radius.pill, ...textStyles.caption, fontWeight: 500, color: toneColour[tone] }}>
    <span aria-hidden style={{ position: 'absolute', top: 0, right: 0, bottom: 0, left: 0, borderRadius: 'inherit', background: 'currentColor', opacity: 0.12 }} />
    <span style={{ position: 'relative' }}>{children}</span>
  </span>
);

/** Number cards in a row that wraps (one card per number, like the Sash dashboard). */
export const StatGrid = ({ children }: { children: ReactNode }) => (
  <div style={{ display: 'grid', gridTemplateColumns: `repeat(auto-fit, minmax(${sizes.railCard}px, 1fr))`, gap: spacing.lg }}>{children}</div>
);
export const StatCard = ({ label, value, hint, tone = 'info' }: { label: string; value: string; hint?: string; tone?: Tone }) => (
  <section style={{ background: themeVar.card, border: themeVar.cardBorder, boxShadow: themeVar.cardShadow, borderRadius: themeVar.cardRadius, padding: themeVar.cardPad, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
    <span style={{ ...textStyles.body, color: themeVar.text }}>{label}</span>
    <span style={{ ...textStyles.h1, fontSize: `calc(${textStyles.h1.fontSize}px * 1.25)`, fontWeight: 600, color: themeVar.text }}>{value}</span>
    {hint ? <span style={{ ...textStyles.caption, color: toneColour[tone] }}>{hint}</span> : null}
  </section>
);""", done_if="export const StatGrid")
p.replace_once(U, "<th key={h} style={{ textAlign: 'left', padding: spacing.sm, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}`, ...textStyles.label, color: themeVar.muted }}>{h}</th>",
 "<th key={h} style={{ textAlign: 'left', padding: `${spacing.sm}px ${themeVar.cellPad}`, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}`, ...textStyles.label, textTransform: 'var(--lx-th-transform)' as CSSProperties['textTransform'], color: themeVar.thColour }}>{h}</th>")
p.replace_once(U, "<td key={j} style={{ padding: spacing.sm, borderBottom:", "<td key={j} style={{ padding: themeVar.cellPad, borderBottom:")
S = "apps/web/src/components/Stats.tsx"
p.rewrite(S, """'use client';
import { spacing } from '@lelelolo/tokens';
import { formatBaht } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Notice, StatCard, StatGrid } from './ui';

type StatsRow = { vendors_total: number; vendors_pending: number; vendors_approved: number; vendors_online: number; customers: number; orders_30d: number; orders_done_30d: number; gross_done_30d_minor: number };

/** Numbers for one franchise, or for every franchise when `franchiseId` is null (master only). The database refuses anyone else. */
export const Stats = ({ franchiseId, refreshKey }: { franchiseId: string | null; refreshKey?: number }) => {
  const client = getClient();
  const { data, error } = useLoad<StatsRow[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    return client.rpc('franchise_stats', { p_franchise: franchiseId });
  }, true, refreshKey);
  const s = data?.[0];
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.md }}>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {s ? (
        <StatGrid>
          <StatCard label="Providers" value={String(s.vendors_total)} />
          <StatCard label="Waiting for approval" value={String(s.vendors_pending)} tone={s.vendors_pending > 0 ? 'warning' : 'muted'} hint={s.vendors_pending > 0 ? 'Needs a decision' : 'Nothing waiting'} />
          <StatCard label="Approved" value={String(s.vendors_approved)} tone="success" />
          <StatCard label="Online now" value={String(s.vendors_online)} tone="success" />
          <StatCard label="Customers" value={String(s.customers)} />
          <StatCard label="Orders, last 30 days" value={String(s.orders_30d)} hint="Last 30 days" tone="muted" />
          <StatCard label="Done, last 30 days" value={String(s.orders_done_30d)} hint="Last 30 days" tone="success" />
          <StatCard label="Value done, last 30 days" value={formatBaht(Number(s.gross_done_30d_minor))} hint="Last 30 days" tone="muted" />
        </StatGrid>
      ) : error ? null : <Notice kind="info">Loading…</Notice>}
    </div>
  );
};
""", '8ce79e5f2da7dd39e6fc17cc8c217b26c95f6b27', done_if="StatGrid")
p.apply()
