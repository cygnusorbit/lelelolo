'use client';
import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import {
  DEFAULT_WEB_THEME, WEB_COLOUR_KEYS, WEB_COLOUR_LABELS, WEB_THEMES, WEB_THEME_SPEC, colors, contrastRatio, currentPalette, normalizeHex, parseWebColours, parseWebTheme,
  sizes, spacing, textStyles, webColours, type WebColourKey, type WebColourMap, type WebColourOverrides, type WebThemeKey,
} from '@lelelolo/tokens';
import { Shell } from '../../../components/Shell';
import { Button, Card, Caption, H2, Muted, Notice, Row } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';
import { useSession } from '../../../lib/useSession';
import { allThemeVars, applyWebTheme, forgetStoredWebColours, storedWebColours, storedWebTheme, themeVar } from '../../../lib/webTheme';
import { markWebThemeSynced } from '../../../lib/useWebTheme';

/** A small drawing of one theme: its page, a card and a button, in its own colours, corners, shadow and font. */
const ThemePreview = ({ k, colours }: { k: WebThemeKey; colours: WebColourMap }) => {
  const v = allThemeVars(colours)[k];
  return (
    <span aria-hidden style={{ display: 'block', background: v['--lx-page'], padding: spacing.md, borderRadius: v['--lx-card-radius'], border: `${sizes.borderThin}px solid ${v['--lx-line']}`, fontFamily: v['--lx-font'] }}>
      <span style={{ background: v['--lx-card'], border: v['--lx-card-border'], boxShadow: v['--lx-card-shadow'], borderRadius: v['--lx-card-radius'], padding: spacing.md, display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
        <span style={{ ...textStyles.h3, fontFamily: 'inherit', color: v['--lx-text'] }}>Aa ก ข</span>
        <span style={{ ...textStyles.caption, fontFamily: 'inherit', color: v['--lx-muted'] }}>Card text</span>
        <span style={{ ...textStyles.label, fontFamily: 'inherit', alignSelf: 'flex-start', background: colors.primary, color: colors.primaryText, borderRadius: v['--lx-control-radius'], padding: `${spacing.xs}px ${spacing.md}px` }}>Button</span>
      </span>
    </span>
  );
};

/** One colour of the picked theme: a picker, a hex box, and a button that puts the theme's own value back. */
const ColourRow = ({ k, value, own, changed, warning, onChange, onReset }: { k: WebColourKey; value: string; own: string; changed: boolean; warning: string | null; onChange: (v: string) => void; onReset: () => void }) => {
  const valid = normalizeHex(value);
  const id = `theme-colour-${k}`;
  const label = WEB_COLOUR_LABELS[k];
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: spacing.md, flex: '1 1 280px', minWidth: 260 }}>
      <input
        aria-label={`${label.name} picker`} type="color" value={(valid ?? own).toLowerCase()} onChange={(e) => onChange(e.target.value.toUpperCase())}
        style={{ width: sizes.searchBar, height: sizes.searchBar, padding: 0, flexShrink: 0, border: `${sizes.borderThin}px solid ${themeVar.line}`, borderRadius: themeVar.controlRadius, background: themeVar.card, cursor: 'pointer' }}
      />
      <label htmlFor={id} style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1 }}>
        <span style={{ ...textStyles.h3 }}>{label.name}</span>
        <Caption>{label.help}</Caption>
        <input
          id={id} value={value} maxLength={7} spellCheck={false} onChange={(e) => onChange(e.target.value)} aria-invalid={valid === null}
          style={{ minHeight: sizes.searchBar - spacing.sm, padding: `0 ${spacing.md}px`, borderRadius: themeVar.controlRadius, border: `${sizes.borderThin}px solid ${valid ? themeVar.line : themeVar.danger}`, ...textStyles.body, fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', background: themeVar.card, color: themeVar.text, width: '100%', boxSizing: 'border-box' }}
        />
        {valid === null ? <Caption>Use 6 digits, like #6C5FFC.</Caption> : null}
        {warning ? <Caption>{warning}</Caption> : null}
      </label>
      <Button label="Reset" variant="secondary" disabled={!changed} onClick={onReset} />
    </div>
  );
};

/** Text that is hard to read on a page or card gets a hint (not a block: the person decides). */
const readableHint = (k: WebColourKey, now: Record<WebColourKey, string>): string | null => {
  if (k !== 'text' && k !== 'muted') return null;
  const need = k === 'text' ? 4.5 : 3;
  for (const back of [now.card, now.page]) {
    if (normalizeHex(now[k]) && normalizeHex(back) && contrastRatio(now[k], back) < need) return `Hard to read on the ${back === now.card ? 'cards' : 'page'} (needs ${need}:1).`;
  }
  return null;
};

type SavedLook = { theme?: unknown; colours?: unknown } | null;

/** Look and feel > Theme: how this website looks for the signed-in person. Saved to their account; nobody else is affected. */
export default function ThemeSettings() {
  const client = getClient();
  const session = useSession();
  const userId = session.status === 'signed_in' ? session.profile?.id ?? null : null;
  const { busy, message, run } = useAction();
  const saved = useLoad<SavedLook>(async () => (client ? client.rpc('get_web_look') : { data: null, error: { message: 'not connected' } }), userId !== null, userId);
  const savedKey: WebThemeKey | null = parseWebTheme(saved.data?.theme);
  const savedColours = parseWebColours(saved.data?.colours);
  const [picked, setPicked] = useState<WebThemeKey>(DEFAULT_WEB_THEME);
  const [draft, setDraft] = useState<WebColourMap>({});
  const touched = useRef(false);
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const palette = currentPalette();

  // Start from what is on screen (the browser copy), then from the account once it answers, unless the person already changed something.
  useEffect(() => { if (!touched.current) { setPicked(storedWebTheme()); setDraft(storedWebColours()); } }, []);
  useEffect(() => { if (!saved.loading && !saved.error && !touched.current) { setPicked(savedKey ?? DEFAULT_WEB_THEME); setDraft(savedColours); } },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [saved.loading, saved.error, saved.data]);
  // Leaving the page without saving: put back the look this browser remembers (the saved one).
  useEffect(() => () => { applyWebTheme(storedWebTheme(), false); }, []);

  const overrides: WebColourOverrides = draft[picked] ?? {};
  const own = webColours(picked, palette);
  const now = webColours(picked, palette, overrides);
  const preview = (theme: WebThemeKey, map: WebColourMap) => applyWebTheme(theme, false, map[theme] ?? {});

  const pick = (k: WebThemeKey, focus = false) => {
    touched.current = true;
    setPicked(k);
    preview(k, draft);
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
  const setColour = (k: WebColourKey, value: string) => {
    touched.current = true;
    const next = { ...overrides };
    const hex = normalizeHex(value);
    // A value that is not a full colour yet is kept as typed in the box only; it is applied once it is valid.
    if (hex === null) { setDraft({ ...draft, [picked]: { ...next, [k]: value } }); return; }
    if (hex.toUpperCase() === own[k].toUpperCase()) delete (next as Record<string, string>)[k]; else (next as Record<string, string>)[k] = hex.toUpperCase();
    const map = { ...draft, [picked]: next };
    setDraft(map);
    preview(picked, parseWebColours(map));
  };
  const resetColour = (k: WebColourKey) => setColour(k, own[k]);
  const resetAllColours = () => { touched.current = true; const map = { ...draft }; delete (map as Record<string, unknown>)[picked]; setDraft(map); preview(picked, map); };

  const cleanDraft = parseWebColours(draft);
  const savedFor = savedColours[picked] ?? {};
  const sameColours = JSON.stringify(cleanDraft[picked] ?? {}) === JSON.stringify(savedFor);
  const dirty = picked !== savedKey || !sameColours;
  const hasInvalid = Object.values(overrides).some((v) => normalizeHex(v) === null);
  const changedCount = Object.keys(cleanDraft[picked] ?? {}).length;

  const save = () => run(async () => (client ? client.rpc('set_web_look', { p_theme: picked, p_colours: { ...savedColours, ...cleanDraft } }) : { error: { message: 'not connected' } }),
    `Saved: ${WEB_THEME_SPEC[picked].label}${changedCount > 0 ? ` with ${changedCount} colour${changedCount === 1 ? '' : 's'} changed` : ''}. It follows you to any browser you sign in on.`,
    async () => { applyWebTheme(picked, true, cleanDraft[picked] ?? {}); markWebThemeSynced(userId); touched.current = false; await saved.reload(); });
  const reset = () => run(async () => (client ? client.rpc('reset_web_theme') : { error: { message: 'not connected' } }),
    `Back to the default theme (${WEB_THEME_SPEC[DEFAULT_WEB_THEME].label}) with its own colours.`,
    async () => { forgetStoredWebColours(); applyWebTheme(DEFAULT_WEB_THEME, true); markWebThemeSynced(userId); touched.current = false; setPicked(DEFAULT_WEB_THEME); setDraft({}); await saved.reload(); });

  return (
    <Shell area="staff" title="Theme">
      <Card>
        <H2>Website theme</H2>
        <Muted>Changes how this website looks for you only. Other staff, customers and vendors are not affected, and the apps keep their own look. The brand colour always comes from Appearance.</Muted>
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
                  flex: '1 1 0', minWidth: sizes.phonePreview - spacing.xxl, maxWidth: sizes.phonePreview + spacing.xxl, textAlign: 'left', cursor: 'pointer', fontFamily: 'inherit', color: themeVar.text,
                  display: 'flex', flexDirection: 'column', gap: spacing.sm, padding: spacing.md, background: themeVar.card, borderRadius: themeVar.cardRadius,
                  // The picked theme is shown by a thick brand-colour edge (project rule: no check marks); the others keep a thin line in the same space.
                  border: on ? `${sizes.borderThick}px solid ${colors.primary}` : `${sizes.borderThick}px solid ${themeVar.line}`,
                }}
              >
                <ThemePreview k={k} colours={cleanDraft} />
                <span style={{ ...textStyles.h3 }}>{WEB_THEME_SPEC[k].label}{k === DEFAULT_WEB_THEME ? ' (default)' : ''}</span>
                <Caption>{WEB_THEME_SPEC[k].description}</Caption>
                {saved.loading || saved.error ? null : k === savedKey ? <Caption>Saved for you</Caption> : savedKey === null && k === DEFAULT_WEB_THEME ? <Caption>In use (nothing saved yet)</Caption> : null}
              </button>
            );
          })}
        </div>
        <Muted>Click a theme to see it on this page. It is kept only after you press Save.</Muted>
      </Card>

      <Card>
        <H2>{`Colours of ${WEB_THEME_SPEC[picked].label}`}</H2>
        <Muted>Every colour of this theme can be changed. A change is shown on this page at once and is kept only after you press Save. Each theme keeps its own colours. The brand colour is set in Appearance.</Muted>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.lg }}>
          {WEB_COLOUR_KEYS.map((k) => (
            <ColourRow
              key={k} k={k} value={overrides[k] ?? own[k]} own={own[k]} changed={overrides[k] !== undefined} warning={readableHint(k, now)}
              onChange={(v) => setColour(k, v)} onReset={() => resetColour(k)}
            />
          ))}
        </div>
        <Row>
          <Button label={`Reset all ${WEB_THEME_SPEC[picked].label} colours`} variant="secondary" disabled={busy || Object.keys(overrides).length === 0} onClick={resetAllColours} />
        </Row>
      </Card>

      <Row>
        <Button label="Save" disabled={busy || saved.loading || hasInvalid || (savedKey !== null && !dirty)} onClick={() => { void save(); }} />
        <Button label="Back to default" variant="secondary" disabled={busy || saved.loading || savedKey === null} onClick={() => { void reset(); }} />
        {hasInvalid ? <Caption>Fix the colours marked red before saving.</Caption> : null}
      </Row>
    </Shell>
  );
}
