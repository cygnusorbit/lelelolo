'use client';
import type { CSSProperties, ReactNode } from 'react';
import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';

/** The website does not use the app's text settings, so its roles are read once. */
const base: CSSProperties = { ...textStyles.body };

export const H1 = ({ children }: { children: ReactNode }) => <h1 style={{ ...textStyles.h1, margin: 0 }}>{children}</h1>;
export const H2 = ({ children }: { children: ReactNode }) => <h2 style={{ ...textStyles.h2, margin: 0 }}>{children}</h2>;
export const H3 = ({ children }: { children: ReactNode }) => <h3 style={{ ...textStyles.h3, margin: 0 }}>{children}</h3>;
export const Muted = ({ children }: { children: ReactNode }) => <p style={{ ...textStyles.bodyMuted, margin: 0 }}>{children}</p>;
export const Label = ({ children }: { children: ReactNode }) => <span style={{ ...textStyles.label }}>{children}</span>;
export const Caption = ({ children }: { children: ReactNode }) => <span style={{ ...textStyles.caption }}>{children}</span>;
export const Stack = ({ children, gap = spacing.md }: { children: ReactNode; gap?: number }) => <div style={{ display: 'flex', flexDirection: 'column', gap }}>{children}</div>;
export const Row = ({ children, gap = spacing.sm }: { children: ReactNode; gap?: number }) => <div style={{ display: 'flex', flexWrap: 'wrap', gap, alignItems: 'center' }}>{children}</div>;

export const Card = ({ children }: { children: ReactNode }) => (
  <section style={{ background: colors.surface, border: `${sizes.borderThin}px solid ${colors.border}`, borderRadius: radius.lg, padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>{children}</section>
);

export const Notice = ({ kind, children }: { kind: 'error' | 'ok' | 'info'; children: ReactNode }) => (
  <p role={kind === 'error' ? 'alert' : 'status'} style={{ ...base, margin: 0, color: kind === 'error' ? colors.danger : kind === 'ok' ? colors.success : colors.textMuted }}>{children}</p>
);

export const Button = ({ label, onClick, variant = 'primary', disabled = false, type = 'button' }: { label: string; onClick?: () => void; variant?: 'primary' | 'secondary'; disabled?: boolean; type?: 'button' | 'submit' }) => (
  <button
    type={type}
    onClick={onClick}
    disabled={disabled}
    style={{
      minHeight: minHitArea, padding: `0 ${spacing.lg}px`, borderRadius: radius.md, ...textStyles.h3, cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1,
      background: variant === 'primary' ? colors.primary : colors.background, color: variant === 'primary' ? colors.primaryText : colors.text,
      border: variant === 'primary' ? 'none' : `${sizes.borderThin}px solid ${colors.border}`,
    }}
  >{label}</button>
);

const inputStyle: CSSProperties = { minHeight: minHitArea, padding: `0 ${spacing.md}px`, borderRadius: radius.md, border: `${sizes.borderThin}px solid ${colors.border}`, ...textStyles.body, background: colors.background, boxSizing: 'border-box', width: '100%' };

export const Field = ({ label, value, onChange, placeholder, type = 'text', inputMode, maxLength }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string; type?: string; inputMode?: 'text' | 'numeric' | 'decimal' | 'tel'; maxLength?: number }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
    <span style={{ ...textStyles.h3 }}>{label}</span>
    <input style={inputStyle} value={value} type={type} inputMode={inputMode} maxLength={maxLength} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
  </label>
);

export const Area = ({ label, value, onChange, placeholder, maxLength, rows = 4 }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string; maxLength?: number; rows?: number }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 240 }}>
    <span style={{ ...textStyles.h3 }}>{label}</span>
    <textarea style={{ ...inputStyle, padding: spacing.md, fontFamily: 'inherit' }} rows={rows} value={value} maxLength={maxLength} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
  </label>
);

export const Select = ({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: readonly { value: string; label: string }[] }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: 160 }}>
    <span style={{ ...textStyles.h3 }}>{label}</span>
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
      <thead><tr>{head.map((h) => <th key={h} style={{ textAlign: 'left', padding: spacing.sm, borderBottom: `${sizes.borderThin}px solid ${colors.border}`, ...textStyles.label, color: colors.textMuted }}>{h}</th>)}</tr></thead>
      <tbody>
        {rows.length === 0 ? <tr><td colSpan={head.length} style={{ padding: spacing.md, color: colors.textMuted }}>{loading ? 'Loading…' : empty}</td></tr> : null}
        {rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} style={{ padding: spacing.sm, borderBottom: `${sizes.borderThin}px solid ${colors.border}`, verticalAlign: 'middle' }}>{c}</td>)}</tr>)}
      </tbody>
    </table>
  </div>
);
