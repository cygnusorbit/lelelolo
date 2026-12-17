"""Appearance (Master and Franchise): each box (Colours, Text) gets its own tab.
Adds one shared Tabs component to apps/web/src/components/ui.tsx (tokens only, chip height and pill corners from the
Grab standard; selected style = the menu's current-page style in Shell.tsx). Both panels stay mounted (hidden attribute),
so unsaved edits survive a tab switch. The chosen tab is kept in the address (#colours / #text)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("134_appearance-tabs")
UI = "apps/web/src/components/ui.tsx"

p.replace_once(UI,
"""'use client';
import type { CSSProperties, ReactNode } from 'react';
""",
"""'use client';
import { useEffect, useId, useRef, useState } from 'react';
import type { CSSProperties, KeyboardEvent, ReactNode } from 'react';
""", done_if="import { useEffect, useId, useRef, useState } from 'react';")

p.replace_once(UI,
"""export const Notice = ({ kind, children }""",
"""export type TabItem = { readonly key: string; readonly label: string; readonly content: ReactNode };

/** One box per tab. Every panel stays mounted (hidden attribute) so unsaved edits survive a switch; the open tab is kept in the
 *  address hash (#key) so a reload or a shared link opens the same tab. Arrow keys, Home and End move between tabs (WAI-ARIA tabs pattern). */
export const Tabs = ({ items }: { items: readonly TabItem[] }) => {
  const id = useId();
  const [active, setActive] = useState(items[0]?.key ?? '');
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const keys = items.map((t) => t.key).join('|');
  useEffect(() => {
    const fromHash = () => { const k = window.location.hash.slice(1); if (keys.split('|').includes(k)) setActive(k); };
    fromHash();
    window.addEventListener('hashchange', fromHash);
    return () => window.removeEventListener('hashchange', fromHash);
  }, [keys]);
  const open = (k: string, focus = false) => {
    setActive(k);
    window.history.replaceState(null, '', `#${k}`);
    if (focus) refs.current[items.findIndex((t) => t.key === k)]?.focus();
  };
  const onKey = (e: KeyboardEvent<HTMLButtonElement>, i: number) => {
    const last = items.length - 1;
    const to = e.key === 'ArrowRight' ? (i === last ? 0 : i + 1) : e.key === 'ArrowLeft' ? (i === 0 ? last : i - 1) : e.key === 'Home' ? 0 : e.key === 'End' ? last : -1;
    const next = items[to];
    if (!next) return;
    e.preventDefault();
    open(next.key, true);
  };
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.lg }}>
      <div role="tablist" style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.sm }}>
        {items.map((t, i) => {
          const on = t.key === active;
          return (
            <button
              key={t.key} ref={(el) => { refs.current[i] = el; }} type="button" role="tab" id={`${id}-tab-${t.key}`}
              aria-selected={on} aria-controls={`${id}-panel-${t.key}`} tabIndex={on ? 0 : -1}
              onClick={() => open(t.key)} onKeyDown={(e) => onKey(e, i)}
              style={{
                minHeight: Math.max(sizes.chip, minHitArea), padding: `0 ${spacing.lg}px`, borderRadius: radius.pill, cursor: 'pointer', fontFamily: 'inherit',
                ...(on ? textStyles.label : textStyles.caption), background: on ? colors.primarySoft : colors.surface, color: on ? colors.primaryInk : colors.textMuted,
                border: `${sizes.borderThin}px solid ${on ? colors.primarySoft : colors.border}`,
              }}
            >{t.label}</button>
          );
        })}
      </div>
      {items.map((t) => (
        <div key={t.key} role="tabpanel" id={`${id}-panel-${t.key}`} aria-labelledby={`${id}-tab-${t.key}`} hidden={t.key !== active}>{t.content}</div>
      ))}
    </div>
  );
};

export const Notice = ({ kind, children }""", done_if="export const Tabs = ")

p.replace_once("apps/web/src/app/admin/appearance/page.tsx",
"""import { TextEditor } from '../../../components/TextEditor';
import { useStyleScope }""",
"""import { TextEditor } from '../../../components/TextEditor';
import { Tabs } from '../../../components/ui';
import { useStyleScope }""")
p.replace_once("apps/web/src/app/admin/appearance/page.tsx",
"""      {scope.ready ? <AppearanceEditor franchiseId={null} scopeLabel={scope.label} /> : null}
      {scope.ready ? <TextEditor franchiseId={null} scopeLabel={scope.label} /> : null}""",
"""      {scope.ready ? (
        <Tabs items={[
          { key: 'colours', label: 'Colours', content: <AppearanceEditor franchiseId={null} scopeLabel={scope.label} /> },
          { key: 'text', label: 'Text', content: <TextEditor franchiseId={null} scopeLabel={scope.label} /> },
        ]} />
      ) : null}""")

p.replace_once("apps/web/src/app/franchise/appearance/page.tsx",
"""import { TextEditor } from '../../../components/TextEditor';
import { useStyleScope }""",
"""import { TextEditor } from '../../../components/TextEditor';
import { Tabs } from '../../../components/ui';
import { useStyleScope }""")
p.replace_once("apps/web/src/app/franchise/appearance/page.tsx",
"""      {scope.ready ? <AppearanceEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}
      {scope.ready ? <TextEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}""",
"""      {scope.ready ? (
        <Tabs items={[
          { key: 'colours', label: 'Colours', content: <AppearanceEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> },
          { key: 'text', label: 'Text', content: <TextEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> },
        ]} />
      ) : null}""")

p.apply()
