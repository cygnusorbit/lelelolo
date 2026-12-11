'use client';
import { useState } from 'react';
import { promoActions, type PromoAction, type PromoRow } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, H2, Muted, Notice, Row, Select, Switch, Table } from './ui';

type Category = { id: string; name: string };
type Draft = { id: string | null; titleEn: string; titleTh: string; bodyEn: string; bodyTh: string; action: PromoAction; categoryId: string; starts: string; ends: string; sort: string; active: boolean };

/** What each promo button does in the customer app, in the admin's words. */
const ACTION_LABEL: Readonly<Record<PromoAction, string>> = {
  look_around: 'Open the map (Look Around)', request_now: 'Start a Request now', rewards: 'Open Rewards', invite: 'Invite friends (Rewards)', affiliate: 'Open the affiliate program', category: 'Open the map on one service',
};
const empty: Draft = { id: null, titleEn: '', titleTh: '', bodyEn: '', bodyTh: '', action: 'look_around', categoryId: '', starts: '', ends: '', sort: '0', active: true };
const day = (iso: string | null) => (iso ? iso.slice(0, 10) : '');
const isDay = (s: string) => s === '' || /^\d{4}-\d{2}-\d{2}$/.test(s);
/** A yyyy-mm-dd day as the start of that day in the browser's time zone. */
const toIso = (s: string): string | null => (s === '' ? null : new Date(`${s}T00:00:00`).toISOString());

/**
 * The promo cards of the customer Home carousel. franchiseId null: promos everyone sees (Master only).
 * A franchise id: promos only that franchise's customers see (the Master, or the franchise's own staff).
 */
export const PromoEditor = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const promos = useLoad<PromoRow[]>(async () => {
    if (!client) return none;
    const q = client.from('home_promos').select('id, franchise_id, title_en, title_th, body_en, body_th, action, category_id, starts_at, ends_at, sort_order, active').order('sort_order').order('created_at');
    return franchiseId === null ? q.is('franchise_id', null) : q.eq('franchise_id', franchiseId);
  }, true, franchiseId);
  const categories = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, name').order('name') : none));
  const [draft, setDraft] = useState<Draft | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();
  const set = (patch: Partial<Draft>) => setDraft((d) => (d ? { ...d, ...patch } : d));

  const save = async () => {
    if (!client || !draft) return;
    setProblem(null);
    if (draft.titleEn.trim() === '' || draft.titleTh.trim() === '') { setProblem('Write the title in English and in Thai.'); return; }
    if (draft.titleEn.length > 60 || draft.titleTh.length > 60 || draft.bodyEn.length > 160 || draft.bodyTh.length > 160) { setProblem('Titles can be 60 characters and text 160.'); return; }
    if (!isDay(draft.starts) || !isDay(draft.ends)) { setProblem('Dates look like 2026-12-31.'); return; }
    if (!/^\d{1,5}$/.test(draft.sort.trim())) { setProblem('Order is a whole number from 0 to 10000.'); return; }
    if (draft.action === 'category' && draft.categoryId === '') { setProblem('Choose the service this promo opens.'); return; }
    const ok = await run(() => client.rpc('save_promo', {
      p_id: draft.id, p_franchise: franchiseId, p_title_en: draft.titleEn.trim(), p_title_th: draft.titleTh.trim(), p_body_en: draft.bodyEn.trim(), p_body_th: draft.bodyTh.trim(),
      p_action: draft.action, p_category: draft.action === 'category' ? draft.categoryId : null, p_starts_at: toIso(draft.starts), p_ends_at: toIso(draft.ends),
      p_sort: Number(draft.sort.trim()), p_active: draft.active,
    }), 'Promo saved.', promos.reload);
    if (ok) setDraft(null);
  };
  const remove = (id: string) => {
    if (!client || !window.confirm('Delete this promo? Customers stop seeing it at once.')) return;
    void run(() => client.rpc('delete_promo', { p_id: id }), 'Promo deleted.', promos.reload);
  };
  const edit = (p: PromoRow) => setDraft({
    id: p.id, titleEn: p.title_en, titleTh: p.title_th, bodyEn: p.body_en, bodyTh: p.body_th, action: p.action, categoryId: p.category_id ?? '',
    starts: day(p.starts_at), ends: day(p.ends_at), sort: String(p.sort_order), active: p.active,
  });
  const categoryName = (id: string | null) => (categories.data ?? []).find((c) => c.id === id)?.name ?? '';

  return (
    <>
      <Card>
        <H2>Promos: {scopeLabel}</H2>
        <Muted>Swipeable cards under the search bar on the customer Home (switch the "Promos" widget on in Home widgets). Each card has a title and a short text in both languages and opens one place in the app. Customers see the promos for everyone plus their own franchise&apos;s, lowest order number first.</Muted>
        {promos.error ? <Notice kind="error">{promos.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Order', 'Title (English / Thai)', 'Opens', 'Dates', 'Shown', '']}
          loading={promos.loading}
          empty="No promos yet."
          rows={(promos.data ?? []).map((p) => [
            String(p.sort_order), `${p.title_en} / ${p.title_th}`, p.action === 'category' ? `${ACTION_LABEL.category}: ${categoryName(p.category_id)}` : ACTION_LABEL[p.action],
            `${day(p.starts_at)} to ${p.ends_at ? day(p.ends_at) : 'no end'}`, p.active ? 'Yes' : 'No',
            <Row key={p.id}><Button label="Edit" variant="secondary" onClick={() => edit(p)} disabled={busy} /><Button label="Delete" variant="secondary" onClick={() => remove(p.id)} disabled={busy} /></Row>,
          ])}
        />
        {draft === null ? <Row><Button label="Add a promo" onClick={() => { setProblem(null); setDraft(empty); }} /></Row> : null}
      </Card>
      {draft ? (
        <Card>
          <H2>{draft.id ? 'Change promo' : 'New promo'}</H2>
          <Field label="Title (English)" value={draft.titleEn} onChange={(v) => set({ titleEn: v })} maxLength={60} />
          <Field label="Title (Thai)" value={draft.titleTh} onChange={(v) => set({ titleTh: v })} maxLength={60} />
          <Field label="Text (English, optional)" value={draft.bodyEn} onChange={(v) => set({ bodyEn: v })} maxLength={160} />
          <Field label="Text (Thai, optional)" value={draft.bodyTh} onChange={(v) => set({ bodyTh: v })} maxLength={160} />
          <Select label="Tapping it" value={draft.action} onChange={(v) => { const a = promoActions.find((x) => x === v); if (a) set({ action: a }); }} options={promoActions.map((a) => ({ value: a, label: ACTION_LABEL[a] }))} />
          {draft.action === 'category' ? <Select label="Service" value={draft.categoryId} onChange={(v) => set({ categoryId: v })} options={[{ value: '', label: 'Choose…' }, ...(categories.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} /> : null}
          <Field label="First day (empty = today)" value={draft.starts} onChange={(v) => set({ starts: v })} placeholder="2026-12-31" maxLength={10} />
          <Field label="Ends on (empty = no end)" value={draft.ends} onChange={(v) => set({ ends: v })} placeholder="2027-01-31" maxLength={10} />
          <Field label="Order (lower shows first)" value={draft.sort} onChange={(v) => set({ sort: v })} inputMode="numeric" maxLength={5} />
          <Switch label="Shown to customers" value={draft.active} onChange={(v) => set({ active: v })} />
          {problem ? <Notice kind="error">{problem}</Notice> : null}
          <Row><Button label={busy ? 'Saving…' : 'Save promo'} onClick={() => { void save(); }} disabled={busy} /><Button label="Cancel" variant="secondary" onClick={() => setDraft(null)} disabled={busy} /></Row>
        </Card>
      ) : null}
    </>
  );
};
