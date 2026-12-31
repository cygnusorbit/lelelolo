'use client';
import { useEffect, useState, type ReactNode } from 'react';
import {
  colors, contrastRatio, cssShadowFor, defaultLook, defaultPalette, derivedColors, FULL_ROUND_FROM, inkFor, LOOK_LIMITS, normalizeHex, parseLook, parsePalette, radiusFor, readableText, SERVICE_ICON_STYLES, SHADOWS, sizes,
  spacing, spacingFor, SPACES, TAB_ICON_STYLES, textStyles, type Look, type Palette, type ServiceIconStyle, type ShadowStyle, type SpaceStyle, type TabIconStyle,
} from '@lelelolo/tokens';
import { fromLook, toLookInput, toPaletteInput, type AppearanceRow, type LookRow } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { themeVar } from '../lib/webTheme';
import { IonFontFace, IonIcon } from './IonIcon';
import { Button, Card, Muted, Notice, Row, Stack, Switch } from './ui';

type StoredRow = LookRow & { franchise_id: string | null; country_id: string | null };
const PICTURES = 'look-pictures';
const PICTURE_TYPES: Readonly<Record<string, string>> = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' };
const PICTURE_MAX_BYTES = 500_000;
const NOT_CONNECTED = { error: { message: 'not connected' } };

/** One look being edited (the platform's, a Country's or a white-label franchise's). The panels below share it, because it is saved as one row. */
export const useLookDraft = (franchiseId: string | null, countryId: string | null, scopeLabel: string) => {
  const client = getClient();
  const action = useAction();
  const scope = `${franchiseId}|${countryId}`;
  const stored = useLoad<StoredRow[]>(async () => (client ? client.rpc('get_app_look', { p_franchise: franchiseId, p_country: countryId }) : { data: null, ...NOT_CONNECTED }), true, scope);
  const palette = useLoad<AppearanceRow[]>(async () => (client ? (countryId ? client.rpc('get_country_appearance', { p_country: countryId }) : client.rpc('get_appearance', { p_franchise: franchiseId })) : { data: null, ...NOT_CONNECTED }), true, scope);
  const row = stored.data?.[0] ?? null;
  const saved = row ? parseLook(toLookInput(row)) : null;
  const [draft, setDraft] = useState<Look>({ ...defaultLook });
  useEffect(() => { if (row) setDraft(parseLook(toLookInput(row)) ?? { ...defaultLook }); }, [row]);
  const own = row !== null && row.franchise_id === franchiseId && row.country_id === countryId;
  const colourRow = palette.data?.[0];
  const save = (look: Look = draft, done = 'Saved. The apps use it the next time they start.') =>
    action.run(async () => (client ? client.rpc('set_app_look', { p_franchise: franchiseId, p_country: countryId, p_look: fromLook(look) }) : NOT_CONNECTED), done, stored.reload);
  const reset = () => {
    const what = franchiseId === null && countryId === null ? 'Put back the standard corners, shadow, spacing, icons, buttons and pictures for everyone?' : `Remove ${scopeLabel}'s own settings? It will use the platform's.`;
    if (!window.confirm(what)) return;
    void action.run(async () => (client ? client.rpc('reset_app_look', { p_franchise: franchiseId, p_country: countryId }) : NOT_CONNECTED), 'Put back.', stored.reload);
  };
  /** Uploads a picture and saves it straight away, so it can never be left half done. */
  const upload = async (key: 'noPhotoPath' | 'bellPath', name: 'nophoto' | 'bell', file: File | undefined) => {
    if (!file || !client || !saved) return;
    const ext = PICTURE_TYPES[file.type];
    const refused = !ext ? 'Use a PNG, JPG or WebP picture.' : file.size > PICTURE_MAX_BYTES ? 'The picture is too large. Keep it under 500 KB.' : null;
    const path = `${franchiseId ?? countryId ?? 'platform'}/${name}-${Date.now()}.${ext}`;
    await action.run(async () => {
      if (refused) return { error: { message: refused } };
      const up = await client.storage.from(PICTURES).upload(path, file, { contentType: file.type });
      if (up.error) return up;
      return client.rpc('set_app_look', { p_franchise: franchiseId, p_country: countryId, p_look: fromLook({ ...saved, [key]: path }) });
    }, 'Picture saved.', async () => { setDraft((d) => ({ ...d, [key]: path })); await stored.reload(); });
  };
  const pictureUrl = (path: string | null): string | null => (path && client ? client.storage.from(PICTURES).getPublicUrl(path).data.publicUrl : null);
  return {
    draft, set: (patch: Partial<Look>) => setDraft((d) => ({ ...d, ...patch })), saved, save, reset, upload, pictureUrl, scopeLabel,
    palette: (colourRow ? parsePalette(toPaletteInput(colourRow)) : null) ?? { ...defaultPalette },
    changed: saved !== null && JSON.stringify(saved) !== JSON.stringify(draft), inherited: row !== null && !own, isPlatform: franchiseId === null && countryId === null,
    error: stored.error, busy: action.busy, message: action.message, undo: () => { if (saved) setDraft(saved); },
  };
};
export type LookDraft = ReturnType<typeof useLookDraft>;

const Range = ({ label, value, limits, step = 1, unit = 'px', onChange }: { label: string; value: number; limits: readonly [number, number]; step?: number; unit?: string; onChange: (v: number) => void }) => (
  <label style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: sizes.railCard }}>
    <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}: {value} {unit}</span>
    <input type="range" min={limits[0]} max={limits[1]} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} style={{ width: '100%', accentColor: colors.primary }} />
  </label>
);

const Choice = <T extends string>({ label, value, options, onChange }: { label: string; value: T | null; options: readonly { value: T; label: string }[]; onChange: (v: T) => void }) => (
  <div role="group" aria-label={label} style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs, flex: 1, minWidth: sizes.railCard }}>
    <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.sm }}>
      {options.map((o) => {
        const on = o.value === value;
        return (
          <button key={o.value} type="button" aria-pressed={on} onClick={() => onChange(o.value)}
            style={{ minHeight: sizes.searchBar, padding: `0 ${spacing.lg}px`, borderRadius: themeVar.controlRadius, cursor: 'pointer', fontFamily: 'inherit', ...textStyles.body, border: `${sizes.borderThin}px solid ${on ? colors.primary : themeVar.line}`, background: on ? colors.primary : themeVar.card, color: on ? colors.primaryText : themeVar.text }}>{o.label}</button>
        );
      })}
    </div>
  </div>
);

/** A colour that may follow another one: null means "same as". */
const LookColour = ({ label, help, value, fallback, onChange }: { label: string; help: string; value: string | null; fallback: string; onChange: (v: string) => void }) => (
  <label style={{ display: 'flex', alignItems: 'center', gap: spacing.md, minWidth: sizes.railCard, flex: 1 }}>
    <input type="color" aria-label={label} value={(value ?? fallback).toLowerCase()} onChange={(e) => onChange(normalizeHex(e.target.value) ?? fallback)} style={{ width: sizes.searchBar, height: sizes.searchBar, padding: 0, border: `${sizes.borderThin}px solid ${themeVar.line}`, borderRadius: themeVar.controlRadius, background: themeVar.card, cursor: 'pointer' }} />
    <span style={{ display: 'flex', flexDirection: 'column' }}>
      <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
      <span style={{ ...textStyles.caption, color: themeVar.muted }}>{value === null ? `${help} Same as the brand colour now.` : help}</span>
    </span>
  </label>
);

const TABS = ['home', 'receipt', 'chatbubbles', 'gift', 'person-circle'] as const;
const TILES = [['water', 'Plumbing'], ['sparkles', 'Cleaning'], ['flash', 'Electrician'], ['medkit', 'Dentist']] as const;

/** A small phone with the draft: header buttons, service icons, a card, an offer tag, buttons, a slide toggle and the tabs. */
export const LookPreview = ({ look, palette: p, noPhotoUrl }: { look: Look; palette: Palette; noPhotoUrl: string | null }) => {
  const r = radiusFor(look);
  const s = spacingFor(look.space);
  const header = look.headerColor ?? p.primary;
  const { primarySoft } = derivedColors(p);
  const line = look.lineIconColor ?? inkFor(p.primary, p.background);
  const square = (icon: string) => <span style={{ width: sizes.buttonSmall, height: sizes.buttonSmall, borderRadius: r.control, background: p.background, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}><IonIcon name={icon} size={sizes.icon} color={p.text} /></span>;
  const button = (text: string, primary: boolean): ReactNode => <span style={{ flex: 1, height: look.buttonHeight, borderRadius: r.control, display: 'flex', alignItems: 'center', justifyContent: 'center', ...textStyles.h3, background: primary ? p.primary : p.surface, color: primary ? p.primaryText : p.text, border: `${sizes.borderThin}px solid ${primary ? p.primary : p.border}`, boxSizing: 'border-box' }}>{text}</span>;
  return (
    <div aria-label="Preview of the app with these settings" role="img" style={{ width: sizes.phonePreview, border: `${sizes.borderThick}px solid ${colors.text}`, borderRadius: spacing.xl, overflow: 'hidden', background: p.background, flexShrink: 0, position: 'relative' }}>
      <IonFontFace />
      <div style={{ background: header, padding: s.md, display: 'flex', gap: s.sm, alignItems: 'center' }}>
        {look.showScan ? square('scan-outline') : null}
        <span style={{ flex: 1, minWidth: 0, height: sizes.buttonSmall, borderRadius: r.control, ...textStyles.caption, background: p.background, color: p.textMuted, display: 'flex', alignItems: 'center', padding: `0 ${s.sm}px`, whiteSpace: 'nowrap', overflow: 'hidden' }}>Service or shop</span>
        {look.showRewards ? square('gift-outline') : null}
        {look.showAccount ? square('person-circle-outline') : null}
      </div>
      <div style={{ padding: s.lg, display: 'flex', flexDirection: 'column', gap: s.lg }}>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          {TILES.map(([icon, name]) => (
            <span key={name} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: s.xs, ...textStyles.caption, color: p.text }}>
              <IonIcon name={look.serviceIcons === 'line' ? `${icon}-outline` : icon} size={look.serviceIconSize} color={line} />{name}
            </span>
          ))}
        </div>
        <div style={{ borderRadius: r.lg, border: `${sizes.borderThin}px solid ${look.cardLines ? p.border : p.background}`, boxShadow: cssShadowFor(look.shadow), overflow: 'hidden', background: p.background }}>
          <div style={{ height: sizes.cardPhoto, background: noPhotoUrl ? `center / cover url("${noPhotoUrl}")` : primarySoft, position: 'relative' }}>
            <span style={{ position: 'absolute', left: 0, bottom: 0, ...textStyles.label, padding: `${spacing.xs}px ${spacing.sm}px`, background: look.offerColor, color: readableText(look.offerColor) }}>-20%</span>
          </div>
          <div style={{ padding: s.md, display: 'flex', flexDirection: 'column', gap: s.xs }}>
            <span style={{ ...textStyles.h3, color: p.text }}>Shop A</span>
            <span style={{ ...textStyles.caption, color: p.textMuted }}>Plumbing, 1.2 km</span>
          </div>
        </div>
        <div style={{ display: 'flex', gap: s.sm }}>{button('Chat', false)}{button('Order', true)}</div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', ...textStyles.body, color: p.text, paddingBottom: sizes.searchBar }}>Available now
          <span style={{ width: sizes.toggleTrackWidth, height: sizes.toggleTrackHeight, boxSizing: 'border-box', padding: 3, borderRadius: r.control, background: p.primary, display: 'flex', justifyContent: 'flex-end' }}><span style={{ width: sizes.toggleKnob, height: sizes.toggleKnob, borderRadius: Math.max(0, r.control - 3), background: colors.toggleKnob }} /></span>
        </div>
      </div>
      {look.showFloating ? <span style={{ position: 'absolute', right: s.md, bottom: sizes.listRow + s.sm, width: sizes.searchBar, height: sizes.searchBar, borderRadius: r.control, background: p.background, boxShadow: cssShadowFor('strong'), display: 'flex', alignItems: 'center', justifyContent: 'center' }}><IonIcon name="flash" size={sizes.icon} color={line} /></span> : null}
      <div style={{ height: sizes.listRow, borderTop: `${sizes.borderThin}px solid ${p.border}`, display: 'flex', alignItems: 'center', justifyContent: 'space-around' }}>
        {TABS.map((t, i) => <IonIcon key={t} name={look.tabIcons === 'filled' ? t : `${t}-outline`} size={sizes.tabIcon} color={i === 0 ? line : p.textMuted} />)}
      </div>
    </div>
  );
};

/** The frame of every panel: what it is, the controls beside the phone, and Save, Back to standard and Undo. */
const Panel = ({ look, title, help, children }: { look: LookDraft; title: string; help: string; children: ReactNode }) => (
  <Card title={`${title}: ${look.scopeLabel}`}>
    <Muted>{help}</Muted>
    {look.error ? <Notice kind="error">{look.error}</Notice> : null}
    {look.inherited ? <Notice kind="info">These are the platform's settings. Saving gives {look.scopeLabel} its own.</Notice> : null}
    {look.message ? <Notice kind={look.message.kind}>{look.message.text}</Notice> : null}
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: spacing.xl, alignItems: 'flex-start' }}>
      <div style={{ flex: 1, minWidth: sizes.phonePreview }}><Stack gap={spacing.lg}>{children}</Stack></div>
      <LookPreview look={look.draft} palette={look.palette} noPhotoUrl={look.pictureUrl(look.draft.noPhotoPath)} />
    </div>
    <Row>
      <Button label={look.busy ? 'Saving…' : 'Save changes'} disabled={look.busy || look.saved === null || (!look.changed && !look.inherited)} onClick={() => { void look.save(); }} />
      <Button label={look.isPlatform ? 'Back to standard' : 'Use platform settings'} variant="secondary" disabled={look.busy || look.saved === null || (!look.isPlatform && look.inherited)} onClick={look.reset} />
      <Button label="Undo changes" variant="secondary" disabled={look.busy || !look.changed} onClick={look.undo} />
    </Row>
  </Card>
);

const CORNERS = { square: [0, 0], small: [4, 4], soft: [10, 12], round: [FULL_ROUND_FROM, 16] } as const;
type CornerKey = keyof typeof CORNERS;
const CORNER_KEYS = Object.keys(CORNERS) as CornerKey[];
const CORNER_LABEL: Readonly<Record<CornerKey, string>> = { square: 'Square', small: 'Slightly soft', soft: 'Soft', round: 'Round' };
const SHADOW_LABEL: Readonly<Record<ShadowStyle, string>> = { none: 'None', soft: 'Soft', strong: 'Strong' };
const SPACE_LABEL: Readonly<Record<SpaceStyle, string>> = { compact: 'Compact', normal: 'Normal', roomy: 'Roomy' };

/** Boxes: corners, shadow, card lines, button height and spacing. */
export const BoxesPanel = ({ look }: { look: LookDraft }) => {
  const { draft, set } = look;
  const preset = CORNER_KEYS.find((k) => CORNERS[k][0] === draft.cornerControl && CORNERS[k][1] === draft.cornerCard) ?? null;
  return (
    <Panel look={look} title="Boxes" help="The shape of every button, field and card in the customer, vendor and Kitchen / BackStore apps. Phones pick it up the next time the app is opened.">
      <Choice label="Corners" value={preset} options={CORNER_KEYS.map((k) => ({ value: k, label: CORNER_LABEL[k] }))} onChange={(k) => set({ cornerControl: CORNERS[k][0], cornerCard: CORNERS[k][1] })} />
      <Row gap={spacing.lg}>
        <Range label="Buttons and fields" value={draft.cornerControl} limits={LOOK_LIMITS.cornerControl} onChange={(v) => set({ cornerControl: v })} />
        <Range label="Cards and pictures" value={draft.cornerCard} limits={LOOK_LIMITS.cornerCard} onChange={(v) => set({ cornerCard: v })} />
      </Row>
      <Range label="Button height" value={draft.buttonHeight} limits={LOOK_LIMITS.buttonHeight} step={2} onChange={(v) => set({ buttonHeight: v })} />
      <Row gap={spacing.lg}>
        <Choice label="Shadow" value={draft.shadow} options={SHADOWS.map((v) => ({ value: v, label: SHADOW_LABEL[v] }))} onChange={(shadow) => set({ shadow })} />
        <Choice label="Spacing" value={draft.space} options={SPACES.map((v) => ({ value: v, label: SPACE_LABEL[v] }))} onChange={(space) => set({ space })} />
      </Row>
      <Switch label="Card lines" value={draft.cardLines} onChange={(cardLines) => set({ cardLines })} />
    </Panel>
  );
};

/** Header colour and Offer colour: beside the seven colours, on the Colours tab. */
export const LookColoursPanel = ({ look }: { look: LookDraft }) => {
  const { draft, set, palette } = look;
  return (
    <Panel look={look} title="Header and offers" help="Text on these two colours turns white or dark by itself, so it always stays readable.">
      <LookColour label="Header colour" help="The bar at the top of Home." value={draft.headerColor} fallback={palette.primary} onChange={(headerColor) => set({ headerColor })} />
      {draft.headerColor !== null ? <Row><Button label="Same as brand colour" variant="secondary" onClick={() => set({ headerColor: null })} /></Row> : null}
      <LookColour label="Offer colour" help="Offer tags and the Service badge." value={draft.offerColor} fallback={defaultLook.offerColor} onChange={(offerColor) => set({ offerColor })} />
      {contrastRatio(readableText(draft.offerColor), draft.offerColor) < 4.5 ? <Muted>This colour is in between: small text on it is readable but not strong. A darker or lighter one works better.</Muted> : null}
    </Panel>
  );
};

/** Buttons on Home: which buttons the top bar shows, and the floating one. */
export const HomeButtonsPanel = ({ look }: { look: LookDraft }) => {
  const { draft, set } = look;
  return (
    <Panel look={look} title="Buttons on Home" help="Hidden buttons only leave the Home screen. Rewards and Account stay in the tabs, and Scan stays in Account.">
      <Switch label="Scan" value={draft.showScan} onChange={(showScan) => set({ showScan })} />
      <Switch label="Rewards" value={draft.showRewards} onChange={(showRewards) => set({ showRewards })} />
      <Switch label="Account" value={draft.showAccount} onChange={(showAccount) => set({ showAccount })} />
      <Switch label="Floating Request now" value={draft.showFloating} onChange={(showFloating) => set({ showFloating })} />
    </Panel>
  );
};

const PictureField = ({ look, label, help, name, field }: { look: LookDraft; label: string; help: string; name: 'nophoto' | 'bell'; field: 'noPhotoPath' | 'bellPath' }) => {
  const url = look.pictureUrl(look.draft[field]);
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: spacing.md }}>
      {url ? <img alt={label} src={url} style={{ width: sizes.cardPhoto, height: sizes.cardPhoto, objectFit: 'cover', borderRadius: themeVar.controlRadius }} /> : null}
      <div style={{ flex: 1, minWidth: sizes.railCard }}>
        <span style={{ ...textStyles.h3, color: themeVar.text }}>{label}</span>
        <Muted>{url ? help : `${help} The starting picture is used now.`}</Muted>
        <Row>
          <input type="file" accept="image/png,image/jpeg,image/webp" aria-label={`Upload image: ${label}`} disabled={look.busy || look.saved === null} onChange={(e) => { void look.upload(field, name, e.target.files?.[0]); e.target.value = ''; }} />
          {url ? <Button label="Remove picture" variant="secondary" disabled={look.busy} onClick={() => { const next = { ...(look.saved ?? look.draft), [field]: null }; void look.save(next, 'Picture removed.'); }} /> : null}
        </Row>
      </div>
    </div>
  );
};
const ICON_LABEL: Readonly<Record<ServiceIconStyle, string>> = { coloured: 'Coloured', line: 'Line' };
const TAB_LABEL: Readonly<Record<TabIconStyle, string>> = { line: 'Line', filled: 'Filled' };

/** Pictures and icons. The banner and the service pictures have their own pages, because each Country and each service has its own. */
export const PicturesPanel = ({ look }: { look: LookDraft }) => {
  const { draft, set, palette } = look;
  const links: readonly { href: string; label: string }[] = [{ href: '/admin/promos', label: 'Country banner: open Promos' }, { href: '/admin/categories', label: 'Service pictures: open Categories' }];
  return (
    <Panel look={look} title="Pictures and icons" help="PNG, JPG or WebP, under 500 KB. A picture is saved as soon as you upload it.">
      <PictureField look={look} name="nophoto" field="noPhotoPath" label="Vendor without a photo" help="Shown on a card when a vendor has no picture." />
      <PictureField look={look} name="bell" field="bellPath" label="Notification picture" help="Shown on the Notification prompt." />
      <Row>{links.map((l) => <a key={l.href} href={l.href} style={{ ...textStyles.h3, color: colors.primaryInk, minHeight: sizes.searchBar, display: 'inline-flex', alignItems: 'center' }}>{l.label}</a>)}</Row>
      <Row gap={spacing.lg}>
        <Choice label="Service icons" value={draft.serviceIcons} options={SERVICE_ICON_STYLES.map((v) => ({ value: v, label: ICON_LABEL[v] }))} onChange={(serviceIcons) => set({ serviceIcons })} />
        <Choice label="Tab icons" value={draft.tabIcons} options={TAB_ICON_STYLES.map((v) => ({ value: v, label: TAB_LABEL[v] }))} onChange={(tabIcons) => set({ tabIcons })} />
      </Row>
      <Range label="Service icon size" value={draft.serviceIconSize} limits={LOOK_LIMITS.serviceIconSize} step={2} onChange={(v) => set({ serviceIconSize: v })} />
      <LookColour label="Line icon colour" help="Used by line icons." value={draft.lineIconColor} fallback={inkFor(palette.primary, palette.background)} onChange={(lineIconColor) => set({ lineIconColor })} />
      {draft.lineIconColor !== null ? <Row><Button label="Same as brand colour" variant="secondary" onClick={() => set({ lineIconColor: null })} /></Row> : null}
    </Panel>
  );
};
