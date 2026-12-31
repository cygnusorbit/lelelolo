'use client';
import { useEffect, useMemo, useState, type CSSProperties } from 'react';
import { colors as siteColors, contrastProblems, contrastRatio, defaultPalette, derivedColors, fontSizes, fontWeights, inkFor, normalizeHex, PALETTE_KEYS, radius, sizes, spacing, type Palette, type PaletteKey, textStyles } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { themeVar } from '../lib/webTheme';
import { Button, Card, Muted, Notice, Row, Stack } from './ui';

type Row7 = { primary_color: string; primary_text: string; background: string; surface: string; border: string; text_color: string; text_muted: string; scope_franchise: string | null };
const toPalette = (r: Row7): Palette => ({ primary: r.primary_color, primaryText: r.primary_text, background: r.background, surface: r.surface, border: r.border, text: r.text_color, textMuted: r.text_muted });

const LABEL: Readonly<Record<PaletteKey, { name: string; help: string }>> = {
  primary: { name: 'Brand colour', help: 'Home header, buttons, switches, active tab' },
  primaryText: { name: 'Text on brand colour', help: 'Button labels and the home greeting' },
  background: { name: 'Background', help: 'Screens and sheets' },
  surface: { name: 'Cards', help: 'Cards, rows and the search area' },
  border: { name: 'Lines', help: 'Card edges and dividers' },
  text: { name: 'Text', help: 'Titles and body text' },
  textMuted: { name: 'Soft text', help: 'Hints, times and captions' },
};
const RULE_TEXT: Readonly<Record<string, string>> = {
  'text/background': 'Text on Background', 'text/surface': 'Text on Cards', 'textMuted/background': 'Soft text on Background',
  'textMuted/surface': 'Soft text on Cards', 'primaryText/primary': 'Text on brand colour', 'primary/background': 'Brand colour on Background',
};

/** A small phone drawn with the chosen colours: home header and search, service tiles, a card, a button and the tab bar. */
const PhonePreview = ({ p }: { p: Palette }) => {
  const { primarySoft: soft, primaryInk: ink } = derivedColors(p);
  const tile: CSSProperties = { width: sizes.tile - spacing.sm, height: sizes.tile - spacing.sm, borderRadius: radius.md, background: soft, display: 'flex', alignItems: 'center', justifyContent: 'center', color: ink, fontWeight: fontWeights.bold };
  return (
    <div aria-label="Preview of the app with these colours" role="img" style={{ width: sizes.phonePreview, border: `${sizes.borderThick}px solid ${siteColors.text}`, borderRadius: radius.xl, overflow: 'hidden', background: p.background, flexShrink: 0 }}>
      <div style={{ background: p.primary, padding: `${spacing.xl}px ${spacing.lg}px ${spacing.xxl}px`, display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
        <span style={{ ...textStyles.h1, color: p.primaryText }}>Good morning</span>
        <span style={{ background: p.background, color: p.textMuted, borderRadius: radius.control, padding: `${spacing.sm}px ${spacing.lg}px`, fontSize: fontSizes.body }}>Search for a service or shop</span>
      </div>
      <div style={{ marginTop: -spacing.lg, background: p.background, borderRadius: `${radius.xl}px ${radius.xl}px 0 0`, padding: spacing.lg, display: 'flex', flexDirection: 'column', gap: spacing.md }}>
        <span style={{ ...textStyles.h2, color: p.text }}>Services</span>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          {['P', 'C', 'E', 'D'].map((x) => <span key={x} style={tile}>{x}</span>)}
        </div>
        <div style={{ background: p.surface, border: `${sizes.borderThin}px solid ${p.border}`, borderRadius: radius.lg, padding: spacing.md, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
          <span style={{ color: p.text, fontWeight: fontWeights.bold }}>Shop A</span>
          <span style={{ ...textStyles.caption, color: p.textMuted }}>Plumbing · 1.2 km · ★ 4.8</span>
          <span style={{ background: p.primary, color: p.primaryText, borderRadius: radius.md, padding: `${spacing.sm}px`, textAlign: 'center', fontWeight: fontWeights.bold }}>Order</span>
        </div>
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-around', borderTop: `${sizes.borderThin}px solid ${p.border}`, padding: `${spacing.sm}px 0`, fontSize: fontSizes.caption }}>
        <span style={{ color: ink, fontWeight: fontWeights.bold }}>Home</span>
        <span style={{ color: p.textMuted }}>Activity</span>
        <span style={{ color: p.textMuted }}>Messages</span>
        <span style={{ color: p.textMuted }}>Account</span>
      </div>
    </div>
  );
};

const ColourField = ({ k, value, onChange }: { k: PaletteKey; value: string; onChange: (v: string) => void }) => {
  const valid = normalizeHex(value);
  const id = `colour-${k}`;
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: spacing.md, flex: 1 }}>
      <input
        aria-label={`${LABEL[k].name} picker`} type="color" value={(valid ?? '#000000').toLowerCase()} onChange={(e) => onChange(e.target.value.toUpperCase())}
        style={{ width: sizes.searchBar, height: sizes.searchBar, padding: 0, border: `${sizes.borderThin}px solid ${siteColors.border}`, borderRadius: themeVar.controlRadius, background: siteColors.background, cursor: 'pointer' }}
      />
      <label htmlFor={id} style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1 }}>
        <span style={{ ...textStyles.h3, color: siteColors.text }}>{LABEL[k].name}</span>
        <span style={{ ...textStyles.caption, color: siteColors.textMuted }}>{LABEL[k].help}</span>
        <input
          id={id} value={value} maxLength={7} spellCheck={false} onChange={(e) => onChange(e.target.value)} aria-invalid={valid === null}
          style={{ minHeight: sizes.searchBar - spacing.sm, padding: `0 ${spacing.md}px`, borderRadius: themeVar.controlRadius, border: `${sizes.borderThin}px solid ${valid ? siteColors.border : siteColors.danger}`, fontSize: fontSizes.body, fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', color: siteColors.text, background: siteColors.background, boxSizing: 'border-box', width: '100%' }}
        />
      </label>
    </div>
  );
};

/** Edit the seven app colours for one scope, with a live preview and the same readability rules the database enforces. */
export const AppearanceEditor = ({ franchiseId, scopeLabel, countryId = null }: { franchiseId: string | null; scopeLabel: string; countryId?: string | null }) => {
  const client = getClient();
  const { busy, message, run } = useAction();
  const stored = useLoad<Row7[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    if (countryId) {
      // A country's own colours; with none yet, start from the platform colours (shown as "inherited").
      const own = await client.from('country_appearance').select('primary_color, primary_text, background, surface, border, text_color, text_muted').eq('country_id', countryId);
      if (own.error) return { data: null, error: own.error };
      if (own.data.length > 0) return { data: own.data.map((r) => ({ ...r, scope_franchise: countryId })), error: null };
    }
    return client.rpc('get_appearance', { p_franchise: franchiseId });
  }, true, `${franchiseId}|${countryId}`);
  const row = stored.data?.[0] ?? null;
  const [draft, setDraft] = useState<Record<PaletteKey, string>>({ ...defaultPalette });
  useEffect(() => { if (row) setDraft(toPalette(row)); }, [row]);

  const parsed = useMemo(() => {
    const out: Partial<Palette> = {};
    for (const k of PALETTE_KEYS) { const v = normalizeHex(draft[k]); if (v) out[k] = v; }
    return PALETTE_KEYS.every((k) => out[k] !== undefined) ? { ...defaultPalette, ...out } : null;
  }, [draft]);
  const problems = parsed ? contrastProblems(parsed) : [];
  const inherited = (franchiseId !== null || countryId !== null) && row !== null && row.scope_franchise === null;
  const changed = parsed !== null && row !== null && PALETTE_KEYS.some((k) => parsed[k] !== toPalette(row)[k]);
  const preview = parsed ?? (row ? toPalette(row) : { ...defaultPalette });

  const save = () => run(async () => (client && parsed ? client.rpc(countryId ? 'set_country_appearance' : 'set_appearance', {
    ...(countryId ? { p_country: countryId } : { p_franchise: franchiseId }), p_primary: parsed.primary, p_primary_text: parsed.primaryText, p_background: parsed.background, p_surface: parsed.surface,
    p_border: parsed.border, p_text: parsed.text, p_text_muted: parsed.textMuted,
  }) : { error: { message: 'not connected' } }), 'Colours saved. The apps use them the next time they start.', stored.reload);
  const reset = () => {
    const what = countryId ? `Remove ${scopeLabel}'s own colours? Its territories will use the platform colours.` : franchiseId === null ? 'Put back the default colours for everyone?' : `Remove ${scopeLabel}'s own colours? It will use the platform colours.`;
    if (!window.confirm(what)) return;
    void run(async () => (client ? (countryId ? client.rpc('reset_country_appearance', { p_country: countryId }) : client.rpc('reset_appearance', { p_franchise: franchiseId })) : { error: { message: 'not connected' } }), 'Colours reset.', stored.reload);
  };

  return (
    <Card title={`Colours: ${scopeLabel}`}>
      <Muted>Changes reach a phone the next time the app is opened. Text must stay readable: the page checks contrast the same way the database does (WCAG 2.1 AA).</Muted>
      {stored.error ? <Notice kind="error">{stored.error}</Notice> : null}
      {inherited ? <Notice kind="info">{countryId ? 'This country uses the platform colours now. Saving gives it its own theme.' : 'This franchise uses the platform colours now. Saving gives it its own.'}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.xl, alignItems: 'flex-start' }}>
        <div style={{ flex: 1, minWidth: sizes.phonePreview }}>
          <Stack gap={spacing.md}>
            {PALETTE_KEYS.map((k) => <ColourField key={k} k={k} value={draft[k]} onChange={(v) => setDraft((d) => ({ ...d, [k]: v }))} />)}
          </Stack>
        </div>
        <PhonePreview p={preview} />
      </div>
      {parsed === null ? <Notice kind="error">Every colour must be a hex value like #1494B8.</Notice> : null}
      {problems.map((pr) => (
        <Notice key={`${pr.fore}/${pr.back}`} kind="error">
          {RULE_TEXT[`${pr.fore}/${pr.back}`] ?? `${pr.fore} on ${pr.back}`} is hard to read: contrast {pr.ratio.toFixed(2)}:1, needs at least {pr.min}:1.
        </Notice>
      ))}
      {parsed && problems.length === 0 ? <Muted>Brand colour on white: {contrastRatio(parsed.primary, parsed.background).toFixed(2)}:1. Small text in the brand colour uses a darker shade automatically ({inkFor(parsed.primary, parsed.background)}).</Muted> : null}
      <Row>
        <Button label="Save colours" disabled={busy || parsed === null || problems.length > 0 || (!changed && !inherited)} onClick={() => { void save(); }} />
        <Button label={franchiseId === null && !countryId ? 'Back to default colours' : 'Use platform colours'} variant="secondary" disabled={busy || ((franchiseId !== null || countryId !== null) && inherited)} onClick={reset} />
        <Button label="Undo changes" variant="secondary" disabled={busy || !row} onClick={() => { if (row) setDraft(toPalette(row)); }} />
      </Row>
    </Card>
  );
};
