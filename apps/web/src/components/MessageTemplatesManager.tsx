'use client';
import { useMemo, useState } from 'react';
import { MESSAGE_TRANSLATE_BATCH, createMessageTemplatesApi, type MessageTemplate, type MessageTemplateText } from '@lelelolo/supabase';
import { spacing } from '@lelelolo/tokens';
import { batchesOf } from '../lib/appWordingRows';
import { buildRows, englishProblem, filterRows, isMissing, textProblem, type TemplateRow } from '../lib/messageTemplateRows';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Badge, Button, Card, Field, Muted, Notice, Row, Select, Stack, Switch, Table } from './ui';

type LanguageRow = { code: string; name_en: string; native_name: string };
const PAGE = 10;
type Draft = { title: string; body: string };

/** Master: every message the apps and the server send (orders, chat, billing, payouts, safety), in English and in every other language. A text saved here is used the next time that message is sent or opened. */
export const MessageTemplatesManager = () => {
  const client = getClient();
  const api = useMemo(() => (client ? createMessageTemplatesApi(client) : null), [client]);
  const languages = useLoad<LanguageRow[]>(async () => (client ? client.from('languages').select('code, name_en, native_name').eq('active', true).neq('code', 'en').order('position') : { data: null, error: { message: 'not connected' } }));
  const [chosen, setChosen] = useState<string>('');
  const language = chosen || languages.data?.[0]?.code || '';
  const templates = useLoad<MessageTemplate[]>(async () => {
    if (!api) return { data: [], error: null };
    const r = await api.listTemplates();
    return r.ok ? { data: r.data, error: null } : { data: null, error: { message: r.message } };
  }, true, 'templates');
  const texts = useLoad<MessageTemplateText[]>(async () => {
    if (!api || !language) return { data: [], error: null };
    const r = await api.listTexts(language);
    return r.ok ? { data: r.data, error: null } : { data: null, error: { message: r.message } };
  }, language !== '', language);
  const [search, setSearch] = useState('');
  const [onlyMissing, setOnlyMissing] = useState(false);
  const [page, setPage] = useState(0);
  const [englishDrafts, setEnglishDrafts] = useState<Record<string, Draft>>({});
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);

  const rows = useMemo(() => buildRows(templates.data ?? [], texts.data ?? []), [templates.data, texts.data]);
  const shown = useMemo(() => filterRows(rows, { search, onlyMissing }), [rows, search, onlyMissing]);
  const missing = useMemo(() => rows.filter(isMissing), [rows]);
  const pages = Math.max(1, Math.ceil(shown.length / PAGE));
  const current = Math.min(page, pages - 1);
  const visible = shown.slice(current * PAGE, current * PAGE + PAGE);
  const englishOf = (r: TemplateRow): Draft => englishDrafts[r.key] ?? { title: r.english.titleEn, body: r.english.bodyEn };
  const draftOf = (r: TemplateRow): Draft => drafts[r.key] ?? { title: r.saved?.title ?? '', body: r.saved?.body ?? '' };
  const languageName = languages.data?.find((l) => l.code === language)?.name_en ?? language;
  const pick = (code: string) => { setChosen(code); setPage(0); setDrafts({}); setNote(null); };
  const without = (d: Record<string, Draft>, key: string) => Object.fromEntries(Object.entries(d).filter(([k]) => k !== key));

  const saveEnglish = async (r: TemplateRow) => {
    if (!api) return;
    const d = englishOf(r);
    const problem = englishProblem(r.english, d.title, d.body);
    if (problem) { setNote({ kind: 'error', text: `${r.key}: ${problem}` }); return; }
    setBusy(true); setNote(null);
    const res = await api.saveTemplate(r.key, d.title.trim(), d.body.trim());
    setBusy(false);
    if (!res.ok) { setNote({ kind: 'error', text: res.message }); return; }
    setEnglishDrafts((e) => without(e, r.key));
    await templates.reload();
    setNote({ kind: 'ok', text: `Saved ${r.key} in English.` });
  };
  const save = async (r: TemplateRow) => {
    if (!api) return;
    const d = draftOf(r);
    const problem = textProblem(r.english, d.title, d.body);
    if (problem) { setNote({ kind: 'error', text: `${r.key}: ${problem}` }); return; }
    setBusy(true); setNote(null);
    const res = await api.saveText(r.key, language, d.title.trim(), d.body.trim(), 'typed');
    setBusy(false);
    if (!res.ok) { setNote({ kind: 'error', text: res.message }); return; }
    setDrafts((e) => without(e, r.key));
    await texts.reload();
    setNote({ kind: 'ok', text: `Saved ${r.key} in ${languageName}.` });
  };
  const remove = async (r: TemplateRow) => {
    if (!api) return;
    setBusy(true); setNote(null);
    const res = await api.removeText(r.key, language);
    setBusy(false);
    if (!res.ok) { setNote({ kind: 'error', text: res.message }); return; }
    setDrafts((e) => without(e, r.key));
    await texts.reload();
    setNote({ kind: 'ok', text: `Removed ${r.key} in ${languageName}. People who use it now read English.` });
  };

  /** Translates every message that still shows English, 20 at a time. A person's own text is never replaced (the database refuses a machine text over a typed one). */
  const translateAll = async () => {
    if (!api || missing.length === 0 || !language) return;
    setBusy(true); setNote(null);
    let written = 0; let skipped = 0; let stopped: string | null = null;
    for (const batch of batchesOf(missing, MESSAGE_TRANSLATE_BATCH)) {
      const r = await api.translate(batch.map((b) => ({ key: b.key, title: b.english.titleEn, body: b.english.bodyEn })), language);
      if (!r.ok) { stopped = r.message; break; }
      for (let i = 0; i < batch.length; i += 1) {
        const text = r.data[i];
        if (text === null || text === undefined) { skipped += 1; continue; }
        const w = await api.saveText(batch[i]!.key, language, text.title, text.body, 'machine');
        if (w.ok && w.data) written += 1; else skipped += 1;
      }
    }
    await texts.reload();
    setBusy(false);
    const tail = `${skipped > 0 ? ` ${skipped} could not be translated or kept (press Translate all again to retry).` : ''}${stopped ? ` Stopped: ${stopped}.` : ''}`;
    setNote({ kind: stopped || skipped > 0 ? 'error' : 'ok', text: `Translate all wrote ${written} message${written === 1 ? '' : 's'} in ${languageName}.${tail}` });
  };

  return (
    <>
      <Card title="Message templates">
        <Muted>Every message the apps and the server send: orders, chat, billing, payouts, documents, Team and safety. Write the English text, then each language. A language with no text here shows English. Keep the {'{values}'} (like {'{shop}'}) exactly: the app fills them in. A change reaches people the next time that message is sent or opened.</Muted>
        {templates.error ? <Notice kind="error">{templates.error}</Notice> : null}
        {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
        {texts.error ? <Notice kind="error">{texts.error}</Notice> : null}
        {note ? <Notice kind={note.kind}>{note.text}</Notice> : null}
        {languages.data && languages.data.length === 0 ? <Notice kind="info">Switch a language on first (Languages) to write messages in it. You can still change the English text below.</Notice> : null}
        <Stack>
          <Row>
            {language ? <Select label="Language" value={language} onChange={pick} options={(languages.data ?? []).map((l) => ({ value: l.code, label: `${l.name_en} (${l.native_name})` }))} /> : null}
            <Field label="Search a key or a text" value={search} onChange={(v) => { setSearch(v); setPage(0); }} maxLength={80} />
            {language ? <Switch label="Only messages that still show English" value={onlyMissing} onChange={(v) => { setOnlyMissing(v); setPage(0); }} /> : null}
          </Row>
          {language ? (
            <Row gap={spacing.md}>
              <Badge tone={missing.length === 0 ? 'success' : 'warning'}>{`${rows.length - missing.length} of ${rows.length} messages have ${languageName}`}</Badge>
              <Button label={busy ? 'Working…' : `Translate all (${missing.length})`} onClick={() => { void translateAll(); }} disabled={busy || missing.length === 0 || !language} />
            </Row>
          ) : null}
          {language ? <Muted>Translate all fills only messages that show English, 20 at a time, and never replaces a text a person wrote. Review machine texts before launch: they are marked Machine.</Muted> : null}
        </Stack>
      </Card>
      <Card title={language ? `Messages in English and ${languageName}` : 'Messages in English'}>
        <Table head={language ? ['Key', 'English', languageName] : ['Key', 'English']} loading={templates.loading} empty="Nothing to show."
          rows={visible.map((r) => {
            const en = englishOf(r);
            const enChanged = en.title.trim() !== r.english.titleEn || en.body.trim() !== r.english.bodyEn;
            const cells = [
              r.key,
              <Stack key="en">
                <Field label="Title (English)" value={en.title} onChange={(v) => setEnglishDrafts((d) => ({ ...d, [r.key]: { ...en, title: v } }))} maxLength={120} />
                <Field label="Text (English)" value={en.body} onChange={(v) => setEnglishDrafts((d) => ({ ...d, [r.key]: { ...en, body: v } }))} maxLength={300} />
                <Button label="Save" onClick={() => { void saveEnglish(r); }} disabled={busy || !enChanged || en.title.trim() === ''} />
              </Stack>,
            ];
            if (!language) return cells;
            const d = draftOf(r);
            const changed = d.title.trim() !== (r.saved?.title ?? '') || d.body.trim() !== (r.saved?.body ?? '');
            return [...cells,
              <Stack key="lang">
                <Field label={`Title (${languageName})`} value={d.title} onChange={(v) => setDrafts((x) => ({ ...x, [r.key]: { ...d, title: v } }))} placeholder="Shows English" maxLength={120} />
                <Field label={`Text (${languageName})`} value={d.body} onChange={(v) => setDrafts((x) => ({ ...x, [r.key]: { ...d, body: v } }))} placeholder="Shows English" maxLength={300} />
                {r.saved ? <Badge tone={r.saved.source === 'machine' ? 'warning' : 'success'}>{r.saved.source === 'machine' ? 'Machine' : 'Typed'}</Badge> : null}
                <Row>
                  <Button label="Save" onClick={() => { void save(r); }} disabled={busy || !changed || d.title.trim() === ''} />
                  {r.saved ? <Button label="Remove" variant="secondary" onClick={() => { void remove(r); }} disabled={busy} /> : null}
                </Row>
              </Stack>,
            ];
          })} />
        <Row>
          <Button label="Back" variant="secondary" onClick={() => setPage(Math.max(0, current - 1))} disabled={current === 0} />
          <Muted>{`Page ${current + 1} of ${pages} (${shown.length} messages)`}</Muted>
          <Button label="Next" variant="secondary" onClick={() => setPage(Math.min(pages - 1, current + 1))} disabled={current >= pages - 1} />
        </Row>
      </Card>
    </>
  );
};
