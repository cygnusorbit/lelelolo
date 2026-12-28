'use client';
import { useState } from 'react';
import { Button, Card, Field, Muted, Notice, Row, Switch, Table } from './ui';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';

type Language = { code: string; name_en: string; native_name: string; right_to_left: boolean; active: boolean; position: number };
type Draft = { isNew: boolean; code: string; nameEn: string; nativeName: string; rightToLeft: boolean; active: boolean; position: string };

const CODE = /^[a-z]{2,3}(-[A-Za-z0-9]{2,8})?$/;
/** The database checks the same: an order from 0 to 9999. */
const positionOk = (text: string) => /^\d+$/.test(text) && Number(text) <= 9999;
const draftProblem = (d: Draft): string | null => {
  if (!CODE.test(d.code.trim())) return 'The code looks like en, th or zh-Hant.';
  if (d.nameEn.trim() === '' || d.nativeName.trim() === '') return 'Write the name in English and in the language itself.';
  if (!positionOk(d.position.trim())) return 'Order is a whole number from 0 to 9999.';
  return null;
};

/** Master: the languages the platform can use. A language added here becomes a chip in the Promos and Notices editors once a Country offers it (Country settings, Languages offered). */
export const LanguagesManager = () => {
  const client = getClient();
  const languages = useLoad<Language[]>(async () => (client ? client.from('languages').select('code, name_en, native_name, right_to_left, active, position').order('position') : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const [draft, setDraft] = useState<Draft | null>(null);
  const list = languages.data ?? [];
  const nextPosition = String(list.reduce((m, l) => Math.max(m, l.position), 0) + 10);
  const problem = draft ? draftProblem(draft) : null;
  const set = (patch: Partial<Draft>) => setDraft((d) => (d ? { ...d, ...patch } : d));
  const save = async () => {
    if (!client || !draft || problem) return;
    const ok = await run(async () => client.rpc('set_language', { p_code: draft.code.trim(), p_name_en: draft.nameEn.trim(), p_native_name: draft.nativeName.trim(), p_right_to_left: draft.rightToLeft, p_active: draft.active, p_position: Number(draft.position.trim()) }), 'Language saved.', languages.reload);
    if (ok) setDraft(null);
  };
  const edit = (l: Language) => setDraft({ isNew: false, code: l.code, nameEn: l.name_en, nativeName: l.native_name, rightToLeft: l.right_to_left, active: l.active, position: String(l.position) });

  return (
    <>
      <Card title="Languages">
        <Muted>The languages the platform can use. English is the base text of everything. Switch a language on to let Countries offer it; a language a Country still offers cannot be switched off. Screens are not mirrored for right-to-left languages yet.</Muted>
        {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table head={['Order', 'Code', 'Name (English)', 'Name in the language', 'Right to left', 'Switched on', '']} loading={languages.loading} empty="No languages yet."
          rows={list.map((l) => [String(l.position), l.code, l.name_en, l.native_name, l.right_to_left ? 'Yes' : 'No', l.active ? 'Yes' : 'No', <Button key={l.code} label="Edit" variant="secondary" onClick={() => edit(l)} disabled={busy} />])} />
        {draft === null ? <Row><Button label="Add a language" onClick={() => setDraft({ isNew: true, code: '', nameEn: '', nativeName: '', rightToLeft: false, active: true, position: nextPosition })} /></Row> : null}
      </Card>
      {draft ? (
        <Card title={draft.isNew ? 'New language' : `Change ${draft.nameEn}`}>
          <Row>
            {draft.isNew ? <Field label="Code (for example vi)" value={draft.code} onChange={(v) => set({ code: v })} maxLength={12} /> : <Muted>{`Code: ${draft.code}`}</Muted>}
            <Field label="Name (English)" value={draft.nameEn} onChange={(v) => set({ nameEn: v })} maxLength={60} />
            <Field label="Name in the language" value={draft.nativeName} onChange={(v) => set({ nativeName: v })} maxLength={60} />
            <Field label="Order (lower shows first)" kind="integer" value={draft.position} onChange={(v) => set({ position: v })} maxLength={4} />
          </Row>
          <Row>
            <Switch label="Written right to left" value={draft.rightToLeft} onChange={(v) => set({ rightToLeft: v })} />
            <Switch label="Switched on" value={draft.active} onChange={(v) => set({ active: v })} />
          </Row>
          {problem ? <Notice kind="error">{problem}</Notice> : null}
          <Row><Button label={busy ? 'Saving…' : 'Save language'} onClick={() => { void save(); }} disabled={busy || problem !== null} /><Button label="Cancel" variant="secondary" onClick={() => setDraft(null)} /></Row>
        </Card>
      ) : null}
    </>
  );
};
