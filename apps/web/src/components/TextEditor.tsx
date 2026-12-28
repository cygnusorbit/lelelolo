'use client';
import { useEffect, useMemo, useState, type CSSProperties } from 'react';
import { colors, defaultTypography, FONT_FAMILIES, FONT_FAMILY_LABEL, FONT_WEIGHT_STYLES, parseTypography, radius, sizes, spacing, TEXT_SCALE_MAX, TEXT_SCALE_MIN, textStyleFor, type FontFamilyKey, type FontWeightStyle, type TextRole, type Typography } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Muted, Notice, Row, Select, Stack } from './ui';

type TypographyRow = { text_scale_pct: number; font_weight: string; font_family: string; scope_franchise: string | null };
const toTypography = (r: TypographyRow): Typography => parseTypography({ textScalePct: r.text_scale_pct, weight: r.font_weight, family: r.font_family }) ?? { ...defaultTypography };

const WEIGHT_LABEL: Readonly<Record<FontWeightStyle, string>> = { light: 'Lighter', standard: 'Standard', bold: 'Bolder' };
const SIZE_PRESETS: readonly { label: string; pct: number }[] = [{ label: 'Small', pct: 90 }, { label: 'Standard', pct: 100 }, { label: 'Large', pct: 115 }];
/** How each font is called in CSS for the preview (the apps use the bundled files, see packages/ui/src/fontFiles.ts). */
const CSS_FAMILY: Readonly<Record<FontFamilyKey, string>> = { system: 'inherit', prompt: 'Prompt, sans-serif', sarabun: 'Sarabun, sans-serif', noto_sans_thai: '"Noto Sans Thai", sans-serif', inter: 'Inter, sans-serif', outfit: 'Outfit, sans-serif' };
const PREVIEW_FONTS_ID = 'lelelolo-preview-fonts';
const PREVIEW_FONTS_HREF = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Thai:wght@400;500;600;700&family=Prompt:wght@400;500;600;700&family=Sarabun:wght@400;500;600;700&display=swap';
const SAMPLE: readonly { role: TextRole; text: string }[] = [
  { role: 'h1', text: 'Screen title · ชื่อหน้าจอ' },
  { role: 'h2', text: 'Section title · หัวข้อส่วน' },
  { role: 'h3', text: 'Card or row title · ชื่อรายการ' },
  { role: 'body', text: 'Body text for descriptions and messages. ข้อความทั่วไปสำหรับคำอธิบาย' },
  { role: 'bodyMuted', text: 'Secondary text. ข้อความรอง' },
  { role: 'label', text: 'LABEL · ป้ายกำกับ' },
  { role: 'caption', text: 'Caption and time · 10:30 น.' },
  { role: 'error', text: 'Something went wrong. เกิดข้อผิดพลาด' },
];

/** Edit text size, weight and font for one scope, with a preview of every text role. Same limits as the database (migration 0038) and the apps (packages/tokens). */
export const TextEditor = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {
  const client = getClient();
  const { busy, message, run } = useAction();
  const stored = useLoad<TypographyRow[]>(async () => (client ? client.rpc('get_typography', { p_franchise: franchiseId }) : { data: null, error: { message: 'not connected' } }), true, franchiseId);
  const row = stored.data?.[0] ?? null;
  const [draft, setDraft] = useState<Typography>({ ...defaultTypography });
  useEffect(() => { if (row) setDraft(toTypography(row)); }, [row]);
  // The preview needs the fonts on this page only; the apps carry their own copies.
  useEffect(() => {
    if (document.getElementById(PREVIEW_FONTS_ID)) return;
    const link = document.createElement('link');
    link.id = PREVIEW_FONTS_ID; link.rel = 'stylesheet'; link.href = PREVIEW_FONTS_HREF;
    document.head.appendChild(link);
  }, []);

  const saved = row ? toTypography(row) : null;
  const inherited = franchiseId !== null && row !== null && row.scope_franchise === null;
  const changed = saved !== null && (draft.textScalePct !== saved.textScalePct || draft.weight !== saved.weight || draft.family !== saved.family);
  const preview = useMemo(() => SAMPLE.map((s) => {
    const st = textStyleFor(s.role, { ...draft, family: 'system' }); // the app's own font file name means nothing in a browser
    const style: CSSProperties = { fontSize: st.fontSize, fontWeight: st.fontWeight, color: st.color, fontFamily: CSS_FAMILY[draft.family], margin: 0 };
    return { ...s, style };
  }), [draft]);

  const save = () => run(async () => (client ? client.rpc('set_typography', { p_franchise: franchiseId, p_scale: draft.textScalePct, p_weight: draft.weight, p_family: draft.family }) : { error: { message: 'not connected' } }),
    'Text settings saved. The apps use them the next time they start.', stored.reload);
  const reset = () => {
    const what = franchiseId === null ? 'Put back the standard text (100%, standard weight, the phone font) for everyone?' : `Remove ${scopeLabel}'s own text settings? It will use the platform text settings.`;
    if (!window.confirm(what)) return;
    void run(async () => (client ? client.rpc('reset_typography', { p_franchise: franchiseId }) : { error: { message: 'not connected' } }), 'Text settings reset.', stored.reload);
  };

  return (
    <Card title={`Text: ${scopeLabel}`}>
      <Muted>One setting for every piece of text in the customer and vendor apps: size, weight and font. Phones pick it up the next time the app is opened. The website itself keeps its standard text.</Muted>
      {stored.error ? <Notice kind="error">{stored.error}</Notice> : null}
      {inherited ? <Notice kind="info">This franchise uses the platform text settings now. Saving gives it its own.</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.xl, alignItems: 'flex-start' }}>
        <div style={{ flex: 1, minWidth: sizes.phonePreview }}>
          <Stack gap={spacing.md}>
            <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
              <span style={{ ...textStyleFor('h3', defaultTypography) }}>Text size: {draft.textScalePct}%</span>
              <input
                type="range" min={TEXT_SCALE_MIN} max={TEXT_SCALE_MAX} step={5} value={draft.textScalePct}
                onChange={(e) => setDraft((d) => ({ ...d, textScalePct: Number(e.target.value) }))}
                style={{ width: '100%', accentColor: colors.primary }}
              />
              <span style={{ ...textStyleFor('caption', defaultTypography) }}>From {TEXT_SCALE_MIN}% to {TEXT_SCALE_MAX}%. Every size in the apps grows or shrinks together.</span>
            </label>
            <Row>
              {SIZE_PRESETS.map((p) => <Button key={p.label} label={`${p.label} (${p.pct}%)`} variant="secondary" disabled={busy} onClick={() => setDraft((d) => ({ ...d, textScalePct: p.pct }))} />)}
            </Row>
            <Select label="Weight" value={draft.weight} onChange={(v) => setDraft((d) => ({ ...d, weight: FONT_WEIGHT_STYLES.find((w) => w === v) ?? d.weight }))} options={FONT_WEIGHT_STYLES.map((w) => ({ value: w, label: WEIGHT_LABEL[w] }))} />
            <Select label="Font" value={draft.family} onChange={(v) => setDraft((d) => ({ ...d, family: FONT_FAMILIES.find((f) => f === v) ?? d.family }))} options={FONT_FAMILIES.map((f) => ({ value: f, label: FONT_FAMILY_LABEL[f] }))} />
            {draft.family === 'inter' ? <Notice kind="info">Inter has no Thai letters: Thai text will use the phone's own font.</Notice> : null}
          </Stack>
        </div>
        <div style={{ flex: 1, minWidth: sizes.phonePreview, display: 'flex', flexDirection: 'column', gap: spacing.sm, padding: spacing.lg, border: `${sizes.borderThin}px solid ${colors.border}`, borderRadius: radius.md, background: colors.surface }}>
          {preview.map((p) => <p key={p.role} style={p.style}>{p.text}</p>)}
        </div>
      </div>
      <Row>
        <Button label="Save text settings" disabled={busy || (!changed && !inherited)} onClick={() => { void save(); }} />
        <Button label={franchiseId === null ? 'Back to standard text' : 'Use platform text'} variant="secondary" disabled={busy || (franchiseId !== null && inherited)} onClick={reset} />
        <Button label="Undo changes" variant="secondary" disabled={busy || !saved} onClick={() => { if (saved) setDraft(saved); }} />
      </Row>
    </Card>
  );
};
