'use client';
import { useEffect, useId, useRef, useState } from 'react';
import type { CSSProperties, KeyboardEvent, ReactNode } from 'react';
import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { cleanField, fieldPreset, fieldProblem, finishField, type FieldKind } from '@lelelolo/types';
import { themeVar } from '../lib/webTheme';

/** The website does not use the app's text settings, so its roles are read once. */
const base: CSSProperties = { ...textStyles.body, color: themeVar.text };

export const H1 = ({ children }: { children: ReactNode }) => <h1 style={{ ...textStyles.h1, color: themeVar.text, margin: 0 }}>{children}</h1>;
export const H2 = ({ children }: { children: ReactNode }) => <h2 style={{ ...textStyles.h2, color: themeVar.text, margin: 0 }}>{children}</h2>;
export const H3 = ({ children }: { children: ReactNode }) => <h3 style={{ ...textStyles.h3, color: themeVar.text, margin: 0 }}>{children}</h3>;
export const Muted = ({ children }: { children: ReactNode }) => <p style={{ ...textStyles.bodyMuted, color: themeVar.muted, margin: 0 }}>{children}</p>;
export const Label = ({ children }: { children: ReactNode }) => <span style={{ ...textStyles.label, color: themeVar.text }}>{children}</span>;
export const Caption = ({ children }: { children: ReactNode }) => <span style={{ ...textStyles.caption, color: themeVar.muted }}>{children}</span>;
export const Stack = ({ children, gap = spacing.md }: { children: ReactNode; gap?: number }) => <div style={{ display: 'flex', flexDirection: 'column', gap }}>{children}</div>;
export const Row = ({ children, gap = spacing.sm }: { children: ReactNode; gap?: number }) => <div style={{ display: 'flex', flexWrap: 'wrap', gap, alignItems: 'flex-end' }}>{children}</div>;

/** A box. With a title it gets a header row (a line under it in Sash); the content sits in the body below. */
export const Card = ({ children, title, action }: { children: ReactNode; title?: ReactNode; action?: ReactNode }) => (
  <section style={{ background: themeVar.card, border: themeVar.cardBorder, boxShadow: themeVar.cardShadow, borderRadius: themeVar.cardRadius, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
    {title ? (
      <header style={{ padding: themeVar.cardHeadPad, borderBottom: themeVar.cardHeadLine, display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: spacing.md }}>
        <h2 style={{ ...textStyles.h2, fontSize: themeVar.cardTitleSize, fontWeight: themeVar.cardTitleWeight, color: themeVar.text, margin: 0 }}>{title}</h2>
        {action ?? null}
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
);

export type TabItem = { readonly key: string; readonly label: string; readonly content: ReactNode };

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
                minHeight: Math.max(sizes.chip, minHitArea), padding: `0 ${spacing.lg}px`, borderRadius: themeVar.controlRadius, cursor: 'pointer', fontFamily: 'inherit',
                ...(on ? textStyles.label : textStyles.caption), background: on ? colors.primarySoft : themeVar.card, color: on ? colors.primaryInk : themeVar.muted,
                border: `${sizes.borderThin}px solid ${on ? colors.primarySoft : themeVar.line}`,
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

export const Notice = ({ kind, children }: { kind: 'error' | 'ok' | 'info'; children: ReactNode }) => (
  <p role={kind === 'error' ? 'alert' : 'status'} style={{ ...base, margin: 0, color: kind === 'error' ? themeVar.danger : kind === 'ok' ? themeVar.success : themeVar.muted }}>{children}</p>
);

export const Button = ({ label, onClick, variant = 'primary', disabled = false, type = 'button' }: { label: string; onClick?: () => void; variant?: 'primary' | 'secondary'; disabled?: boolean; type?: 'button' | 'submit' }) => (
  <button
    type={type}
    onClick={onClick}
    disabled={disabled}
    style={{
      minHeight: minHitArea, padding: `0 ${spacing.lg}px`, borderRadius: themeVar.controlRadius, ...textStyles.h3, fontFamily: 'inherit', cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1,
      background: variant === 'primary' ? colors.primary : themeVar.card, color: variant === 'primary' ? colors.primaryText : themeVar.text,
      border: variant === 'primary' ? 'none' : `${sizes.borderThin}px solid ${themeVar.line}`,
    }}
  >{label}</button>
);

export const inputStyle: CSSProperties = { minHeight: minHitArea, padding: `0 ${spacing.md}px`, borderRadius: themeVar.controlRadius, border: `${sizes.borderThin}px solid ${themeVar.line}`, ...textStyles.body, color: themeVar.text, fontFamily: 'inherit', background: themeVar.card, boxSizing: 'border-box', width: '100%' };

export const Field = ({ label, value, onChange, placeholder, type = 'text', inputMode, maxLength, kind = 'text', currency }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string; type?: string; inputMode?: 'text' | 'numeric' | 'decimal' | 'tel'; maxLength?: number; kind?: FieldKind; currency?: string }) => {
  const preset = fieldPreset(kind);
  const [left, setLeft] = useState(false);
  const problem = fieldProblem(kind, value, currency);
  return (
    <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
      <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
      <input
        style={{ ...inputStyle, ...(left && problem ? { borderColor: colors.danger } : {}) }} value={value} type={kind === 'text' || kind === 'money' || kind === 'integer' || kind === 'percent' || kind === 'code' || kind === 'name' ? type : preset.inputType}
        inputMode={inputMode ?? (kind === 'text' ? undefined : (preset.inputMode as 'text' | 'numeric' | 'decimal' | 'tel'))} maxLength={maxLength ?? preset.maxLength ?? undefined} placeholder={placeholder}
        autoComplete={preset.autoComplete === 'password' ? 'current-password' : preset.autoComplete} autoCapitalize={preset.autoCapitalize} spellCheck={preset.autoCorrect}
        onChange={(e) => onChange(cleanField(kind, e.target.value, currency))} onBlur={() => { setLeft(true); const done = finishField(kind, value); if (done !== value) onChange(done); }}
        aria-invalid={left && problem ? true : undefined}
      />
      {left && problem ? <span style={{ ...textStyles.caption, color: colors.danger }}>{problem}</span> : null}
    </label>
  );
};

export const Area = ({ label, value, onChange, placeholder, maxLength, rows = 4 }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string; maxLength?: number; rows?: number }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 240 }}>
    <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
    <textarea style={{ ...inputStyle, padding: spacing.md }} rows={rows} value={value} maxLength={maxLength} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
  </label>
);

export const Select = ({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: readonly { value: string; label: string }[] }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
    <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
    <select style={inputStyle} value={value} onChange={(e) => onChange(e.target.value)}>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  </label>
);

/** The slide switch used everywhere instead of check boxes (project rule). Works with mouse, touch and keyboard. */
export const Switch = ({ label, value, onChange, disabled = false }: { label: string; value: boolean; onChange: (next: boolean) => void; disabled?: boolean }) => (
  <button
    type="button" role="switch" aria-checked={value} aria-label={label} disabled={disabled} onClick={() => onChange(!value)}
    style={{ display: 'inline-flex', alignItems: 'center', gap: spacing.sm, minHeight: minHitArea, background: 'none', border: 'none', padding: 0, cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1, ...base }}
  >
    <span style={{ position: 'relative', width: sizes.toggleTrackWidth, height: sizes.toggleTrackHeight, borderRadius: radius.pill, background: value ? colors.primary : colors.toggleOff, transition: 'background 120ms' }}>
      <span style={{ position: 'absolute', top: (sizes.toggleTrackHeight - sizes.toggleKnob) / 2, left: value ? sizes.toggleTrackWidth - sizes.toggleKnob - (sizes.toggleTrackHeight - sizes.toggleKnob) / 2 : (sizes.toggleTrackHeight - sizes.toggleKnob) / 2, width: sizes.toggleKnob, height: sizes.toggleKnob, borderRadius: radius.pill, background: colors.toggleKnob, transition: 'left 120ms' }} />
    </span>
    <span>{label}</span>
  </button>
);

export const Table = ({ head, rows, empty, loading = false }: { head: readonly string[]; rows: readonly (readonly ReactNode[])[]; empty: string; loading?: boolean }) => (
  <div style={{ overflowX: 'auto' }}>
    <table style={{ borderCollapse: 'collapse', width: '100%', ...base }}>
      <thead><tr>{head.map((h) => <th key={h} style={{ textAlign: 'left', padding: `${spacing.sm}px ${themeVar.cellPad}`, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}`, ...textStyles.label, textTransform: 'var(--lx-th-transform)' as CSSProperties['textTransform'], color: themeVar.thColour }}>{h}</th>)}</tr></thead>
      <tbody>
        {rows.length === 0 ? <tr><td colSpan={head.length} style={{ padding: spacing.md, color: themeVar.muted }}>{loading ? 'Loading…' : empty}</td></tr> : null}
        {rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} style={{ padding: themeVar.cellPad, borderBottom: `${sizes.borderThin}px solid ${themeVar.line}`, verticalAlign: 'middle' }}>{c}</td>)}</tr>)}
      </tbody>
    </table>
  </div>
);
