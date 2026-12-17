'use client';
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
