'use client';
import { useState } from 'react';
import { colors, normalizeHex, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { dayRangeProblem, promoActions, translationLimit, type PromoAction, type PromoRow } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, Muted, Notice, Row, Select, Switch, Table } from './ui';
import { TranslationEditor, saveExtraTexts } from './TranslationEditor';
import { tooLongProblem, type Texts } from '../lib/translationTexts';

type Category = { id: string; name: string };
type Draft = { id: string | null; titleEn: string; bodyEn: string; action: PromoAction; categoryId: string; starts: string; ends: string; sort: string; active: boolean; placement: 'promo' | 'hero'; background: string | null; pictureEn: string | null; pictureTh: string | null };

/** What each promo button does in the customer app, in the admin's words. */
const ACTION_LABEL: Readonly<Record<PromoAction, string>> = {
  look_around: 'Open the map (Look Around)', request_now: 'Start a Request now', rewards: 'Open Rewards', invite: 'Invite friends (Rewards)', affiliate: 'Open the affiliate program', category: 'Open the map on one service',
};
const empty: Draft = { id: null, titleEn: '', bodyEn: '', action: 'look_around', categoryId: '', starts: '', ends: '', sort: '0', active: true, placement: 'promo', background: null, pictureEn: null, pictureTh: null };
const day = (iso: string | null) => (iso ? iso.slice(0, 10) : '');
const isDay = (s: string) => s === '' || /^\d{4}-\d{2}-\d{2}$/.test(s);
/** A yyyy-mm-dd day as the start of that day in the browser's time zone. */
const toIso = (s: string): string | null => (s === '' ? null : new Date(`${s}T00:00:00`).toISOString());

/**
 * The promo cards of the customer Home carousel. franchiseId null: promos everyone sees (Master only).
 * A franchise id: promos only that franchise's customers see (the Master, or the franchise's own staff).
 */
export const PromoEditor = ({ franchiseId, scopeLabel, countryId = null }: { franchiseId: string | null; scopeLabel: string; countryId?: string | null }) => {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const promos = useLoad<PromoRow[]>(async () => {
    if (!client) return none;
    const q = client.from('home_promos').select('id, franchise_id, title_en, body_en, action, category_id, starts_at, ends_at, sort_order, active, picture_en_path, picture_th_path, placement, background_color').order('sort_order').order('created_at');
    if (franchiseId !== null) return q.eq('franchise_id', franchiseId);
    return countryId === null ? q.is('franchise_id', null).is('country_id', null) : q.is('franchise_id', null).eq('country_id', countryId);
  }, true, `${franchiseId}|${countryId}`);
  const categories = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, name').order('sort_order') : none));
  const [draft, setDraft] = useState<Draft | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [texts, setTexts] = useState<Texts>({});
  const { busy, message, run } = useAction();
  const set = (patch: Partial<Draft>) => setDraft((d) => (d ? { ...d, ...patch } : d));

  const save = async () => {
    if (!client || !draft) return;
    setProblem(null);
    if (draft.titleEn.trim() === '') { setProblem('Write the title in English.'); return; }
    const tooLong = tooLongProblem(texts, (f) => translationLimit('promo', f)) ?? (draft.titleEn.length > translationLimit('promo', 'title') || draft.bodyEn.length > translationLimit('promo', 'body') ? 'Titles can be 60 characters and text 160.' : null);
    if (tooLong) { setProblem(tooLong); return; }
    if (!isDay(draft.starts) || !isDay(draft.ends)) { setProblem('Dates look like 2026-12-31.'); return; }
    if (!/^\d{1,5}$/.test(draft.sort.trim())) { setProblem('Order is a whole number from 0 to 10000.'); return; }
    if (draft.action === 'category' && draft.categoryId === '') { setProblem('Choose the service this promo opens.'); return; }
    const saved = await client.rpc('save_promo', {
      p_id: draft.id, p_franchise: franchiseId, p_title_en: draft.titleEn.trim(), p_body_en: draft.bodyEn.trim(),
      p_action: draft.action, p_category: draft.action === 'category' ? draft.categoryId : null, p_starts_at: toIso(draft.starts), p_ends_at: toIso(draft.ends),
      p_sort: Number(draft.sort.trim()), p_active: draft.active,
    });
    if (saved.error) { setProblem(saved.error.message); return; }
    const id = typeof saved.data === 'string' ? saved.data : draft.id;
    const ok = await run(async () => {
      if (!id) return { error: { message: 'The promo could not be saved.' } };
      const placed = await client.rpc('set_promo_placement', { p_promo: id, p_placement: draft.placement });
      if (placed.error) return placed;
      const coloured = await client.rpc('set_promo_background', { p_promo: id, p_color: draft.placement === 'hero' ? draft.background : null });
      if (coloured.error || franchiseId !== null) return coloured;
      return client.rpc('set_promo_country', { p_promo: id, p_country: countryId });
    }, 'Promo saved.', promos.reload);
    if (!ok) return;
    const extra = id ? await saveExtraTexts('promo', id, texts) : null;
    if (extra) { setProblem(extra); return; }
    setDraft(null);
  };
  const pictureTypes: Readonly<Record<string, string>> = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' };
  const uploadPicture = (lang: 'en' | 'th', file: File | undefined) => {
    if (!client || !draft?.id || !file) return;
    const ext = pictureTypes[file.type];
    if (!ext) { setProblem('Use a PNG, JPG or WebP picture.'); return; }
    if (file.size > 1_000_000) { setProblem('The picture is too large. Keep it under 1 MB.'); return; }
    setProblem(null);
    const id = draft.id;
    const path = `${id}/${lang}-${Date.now()}.${ext}`;
    void run(async () => {
      const up = await client.storage.from('promo-pictures').upload(path, file, { contentType: file.type });
      if (up.error) return { error: up.error };
      return client.rpc('set_promo_picture', { p_promo: id, p_lang: lang, p_path: path });
    }, 'Picture saved.', promos.reload).then((ok) => { if (ok) set(lang === 'en' ? { pictureEn: path } : { pictureTh: path }); });
  };
  const removePicture = (lang: 'en' | 'th') => {
    if (!client || !draft?.id) return;
    const id = draft.id;
    void run(async () => client.rpc('set_promo_picture', { p_promo: id, p_lang: lang, p_path: null }), 'Picture removed.', promos.reload).then((ok) => { if (ok) set(lang === 'en' ? { pictureEn: null } : { pictureTh: null }); });
  };
  const pictureField = (lang: 'en' | 'th', path: string | null) => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: spacing.sm }}>
      <Muted>{lang === 'en' ? 'Picture (English, used when there is no Thai picture)' : 'Picture (Thai, optional)'}</Muted>
      {path && client ? <img alt={`Promo picture in ${lang === 'en' ? 'English' : 'Thai'}`} src={client.storage.from('promo-pictures').getPublicUrl(path).data.publicUrl} style={{ maxWidth: sizes.pageForm, borderRadius: radius.md }} /> : null}
      <Row>
        <input type="file" accept="image/png,image/jpeg,image/webp" aria-label={`Upload the ${lang === 'en' ? 'English' : 'Thai'} picture`} disabled={busy} onChange={(e) => { uploadPicture(lang, e.target.files?.[0]); e.target.value = ''; }} />
        {path ? <Button label="Remove picture" variant="secondary" onClick={() => removePicture(lang)} disabled={busy} /> : null}
      </Row>
    </div>
  );
  const remove = (id: string) => {
    if (!client || !window.confirm('Delete this promo? Customers stop seeing it at once.')) return;
    void run(() => client.rpc('delete_promo', { p_id: id }), 'Promo deleted.', promos.reload);
  };
  const edit = (p: PromoRow) => { setTexts({}); openDraft(p); };
  const openDraft = (p: PromoRow) => setDraft({
    id: p.id, titleEn: p.title_en, bodyEn: p.body_en, action: p.action, categoryId: p.category_id ?? '',
    starts: day(p.starts_at), ends: day(p.ends_at), sort: String(p.sort_order), active: p.active,
    placement: p.placement, background: p.background_color ?? null, pictureEn: p.picture_en_path ?? null, pictureTh: p.picture_th_path ?? null,
  });
  const categoryName = (id: string | null) => (categories.data ?? []).find((c) => c.id === id)?.name ?? '';

  return (
    <>
      <Card title={`Promos: ${scopeLabel}`}>
        <Muted>Swipeable cards under the search bar on the customer Home (Appearance, Home sections: Promos). Each card has a title and a short text in both languages and opens one place in the app. Customers see the promos for everyone plus their own franchise&apos;s, lowest order number first.</Muted>
        {promos.error ? <Notice kind="error">{promos.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Order', 'Title (English)', 'Opens', 'Dates', 'Shown', '']}
          loading={promos.loading}
          empty="No promos yet."
          rows={(promos.data ?? []).map((p) => [
            String(p.sort_order), p.title_en, p.action === 'category' ? `${ACTION_LABEL.category}: ${categoryName(p.category_id)}` : ACTION_LABEL[p.action],
            `${day(p.starts_at)} to ${p.ends_at ? day(p.ends_at) : 'no end'}`, p.active ? 'Yes' : 'No',
            <Row key={p.id}><Button label="Edit" variant="secondary" onClick={() => edit(p)} disabled={busy} /><Button label="Delete" variant="secondary" onClick={() => remove(p.id)} disabled={busy} /></Row>,
          ])}
        />
        {draft === null ? <Row><Button label="Add a promo" onClick={() => { setProblem(null); setTexts({}); setDraft(empty); }} /></Row> : null}
      </Card>
      {draft ? (
        <Card title={draft.id ? 'Change promo' : 'New promo'}>
          <Field label="Title (English)" value={draft.titleEn} onChange={(v) => set({ titleEn: v })} maxLength={60} />
          <Field label="Text (English, optional)" value={draft.bodyEn} onChange={(v) => set({ bodyEn: v })} maxLength={160} />
          <TranslationEditor franchiseId={franchiseId} entity="promo" itemId={draft.id} english={{ title: draft.titleEn, body: draft.bodyEn }} texts={texts} onTexts={setTexts} disabled={busy} />
          <Select label="Where it shows" value={draft.placement} onChange={(v) => set({ placement: v === 'hero' ? 'hero' : 'promo' })} options={[{ value: 'promo', label: 'Promo carousel (swipeable cards)' }, { value: 'hero', label: 'Hero banner (Country banner: the wide picture on Home; needs a picture)' }]} />
          {draft.id ? (
            <>
              {pictureField('en', draft.pictureEn)}
              {pictureField('th', draft.pictureTh)}
              <Muted>{draft.placement === 'hero'
                ? 'The picture fills the full width of Home, and the title and text are written under it, so leave words out of the picture. Best size 1170 x 720, with the main thing on the right. PNG, JPG or WebP, under 1 MB.'
                : 'A card with a picture shows only the picture, so put any words in the picture. Best as a wide picture (about 2 to 1), PNG, JPG or WebP, under 1 MB.'}</Muted>
            </>
          ) : <Muted>Save the promo first, then add its picture.</Muted>}
          {draft.placement === 'hero' ? (
            <Row>
              <label style={{ display: 'flex', alignItems: 'center', gap: spacing.md, ...textStyles.h3 }}>
                <input type="color" value={(draft.background ?? colors.primarySoft).toLowerCase()} onChange={(e) => set({ background: normalizeHex(e.target.value) })} style={{ width: sizes.searchBar, height: sizes.searchBar, padding: 0, borderRadius: radius.control, cursor: 'pointer' }} />
                Banner background{draft.background === null ? " (the app's own colour now)" : ''}
              </label>
              {draft.background !== null ? <Button label="Use the app's own colour" variant="secondary" onClick={() => set({ background: null })} disabled={busy} /> : null}
            </Row>
          ) : null}
          <Select label="Tapping it" value={draft.action} onChange={(v) => { const a = promoActions.find((x) => x === v); if (a) set({ action: a }); }} options={promoActions.map((a) => ({ value: a, label: ACTION_LABEL[a] }))} />
          {draft.action === 'category' ? <Select label="Service" value={draft.categoryId} onChange={(v) => set({ categoryId: v })} options={[{ value: '', label: 'Choose…' }, ...(categories.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} /> : null}
          <Field label="First day (empty = today)" type="date" value={draft.starts} onChange={(v) => set({ starts: v })} />
          <Field label="Ends on (empty = no end)" type="date" value={draft.ends} onChange={(v) => set({ ends: v })} />
          <Field label="Order (lower shows first)" value={draft.sort} onChange={(v) => set({ sort: v })} inputMode="numeric" maxLength={5} />
          <Switch label="Shown to customers" value={draft.active} onChange={(v) => set({ active: v })} />
          {problem ?? dayRangeProblem(draft.starts, draft.ends) ? <Notice kind="error">{problem ?? dayRangeProblem(draft.starts, draft.ends)}</Notice> : null}
          <Row><Button label={busy ? 'Saving…' : 'Save promo'} onClick={() => { void save(); }} disabled={busy || dayRangeProblem(draft.starts, draft.ends) !== null} /><Button label="Cancel" variant="secondary" onClick={() => setDraft(null)} disabled={busy} /></Row>
        </Card>
      ) : null}
    </>
  );
};
