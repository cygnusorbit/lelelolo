'use client';
import { useMemo, useState } from 'react';
import { allMessages } from '@lelelolo/i18n';
import { APP_WORDING_BATCH, createAppWordingApi, type AppWordingText } from '@lelelolo/supabase';
import { spacing } from '@lelelolo/tokens';
import { batchesOf, buildRows, filterRows, isMissing, textProblem, type WordingRow } from '../lib/appWordingRows';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Badge, Button, Card, Field, Muted, Notice, Row, Select, Stack, Switch, Table } from './ui';

type LanguageRow = { code: string; name_en: string; native_name: string };
const PAGE = 25;
const english = allMessages.en as Readonly<Record<string, string>>;
/** Only Thai has built-in wording; every other language starts empty and shows English until a text is saved here. */
const builtIn = (language: string): Readonly<Record<string, string>> | null => (language === 'th' ? (allMessages.th as Readonly<Record<string, string>>) : null);

/** Master: the wording of the apps (buttons, labels, messages) in every language except English. English lives in the apps' code. A saved text shows on phones after they next start the app. */
export const AppWordingManager = () => {
  const client = getClient();
  const api = useMemo(() => (client ? createAppWordingApi(client) : null), [client]);
  const languages = useLoad<LanguageRow[]>(async () => (client ? client.from('languages').select('code, name_en, native_name').eq('active', true).neq('code', 'en').order('position') : { data: null, error: { message: 'not connected' } }));
  const [chosen, setChosen] = useState<string>('');
  const language = chosen || languages.data?.[0]?.code || '';
  const saved = useLoad<AppWordingText[]>(async () => {
    if (!api || !language) return { data: [], error: null };
    const r = await api.list(language);
    return r.ok ? { data: r.data, error: null } : { data: null, error: { message: r.message } };
  }, language !== '', language);
  const [search, setSearch] = useState('');
  const [onlyMissing, setOnlyMissing] = useState(true);
  const [page, setPage] = useState(0);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);

  const rows = useMemo(() => buildRows(english, builtIn(language), saved.data ?? []), [language, saved.data]);
  const shown = useMemo(() => filterRows(rows, { search, onlyMissing }), [rows, search, onlyMissing]);
  const missing = useMemo(() => rows.filter(isMissing), [rows]);
  const pages = Math.max(1, Math.ceil(shown.length / PAGE));
  const current = Math.min(page, pages - 1);
  const visible = shown.slice(current * PAGE, current * PAGE + PAGE);
  const draftOf = (r: WordingRow) => drafts[r.key] ?? r.saved?.text ?? '';
  const languageName = languages.data?.find((l) => l.code === language)?.name_en ?? language;
  const pick = (code: string) => { setChosen(code); setPage(0); setDrafts({}); setNote(null); };

  const save = async (r: WordingRow) => {
    if (!api) return;
    const text = draftOf(r).trim();
    const problem = textProblem(r.english, text);
    if (problem) { setNote({ kind: 'error', text: `${r.key}: ${problem}` }); return; }
    setBusy(true); setNote(null);
    const res = await api.save(r.key, language, text, 'typed');
    setBusy(false);
    if (!res.ok) { setNote({ kind: 'error', text: res.message }); return; }
    setDrafts((d) => Object.fromEntries(Object.entries(d).filter(([k]) => k !== r.key)));
    await saved.reload();
    setNote({ kind: 'ok', text: `Saved ${r.key}.` });
  };
  const remove = async (r: WordingRow) => {
    if (!api) return;
    setBusy(true); setNote(null);
    const res = await api.remove(r.key, language);
    setBusy(false);
    if (!res.ok) { setNote({ kind: 'error', text: res.message }); return; }
    setDrafts((d) => Object.fromEntries(Object.entries(d).filter(([k]) => k !== r.key)));
    await saved.reload();
    setNote({ kind: 'ok', text: `Removed ${r.key}. The app shows ${language === 'th' ? 'its built-in Thai' : 'English'} again.` });
  };
  /** Translates every text that still shows English, 20 at a time. A person's own text is never replaced (the database refuses a machine text over a typed one). */
  const translateAll = async () => {
    if (!api || missing.length === 0) return;
    setBusy(true); setNote(null);
    let written = 0; let skipped = 0; let stopped: string | null = null;
    for (const batch of batchesOf(missing, APP_WORDING_BATCH)) {
      const r = await api.translate(batch.map((b) => ({ key: b.key, text: b.english })), language);
      if (!r.ok) { stopped = r.message; break; }
      for (let i = 0; i < batch.length; i += 1) {
        const text = r.data[i];
        if (text === null || text === undefined) { skipped += 1; continue; }
        const w = await api.save(batch[i]!.key, language, text, 'machine');
        if (w.ok && w.data) written += 1; else skipped += 1;
      }
    }
    await saved.reload();
    setBusy(false);
    const tail = `${skipped > 0 ? ` ${skipped} could not be translated or kept (press Translate all again to retry).` : ''}${stopped ? ` Stopped: ${stopped}.` : ''}`;
    setNote({ kind: stopped || skipped > 0 ? 'error' : 'ok', text: `Translate all wrote ${written} text${written === 1 ? '' : 's'} in ${languageName}.${tail}` });
  };

  return (
    <>
      <Card title="App wording">
        <Muted>The words in the apps (buttons, labels, messages) in every language except English. English is built into the apps. Thai is built in too, and a text saved here replaces it. A language with no text here shows English. Phones pick up changes the next time the app starts.</Muted>
        {languages.error ? <Notice kind="error">{languages.error}</Notice> : null}
        {saved.error ? <Notice kind="error">{saved.error}</Notice> : null}
        {note ? <Notice kind={note.kind}>{note.text}</Notice> : null}
        {languages.data && languages.data.length === 0 ? <Notice kind="info">Switch a language on first (Languages).</Notice> : null}
        {language ? (
          <Stack>
            <Row>
              <Select label="Language" value={language} onChange={pick} options={(languages.data ?? []).map((l) => ({ value: l.code, label: `${l.name_en} (${l.native_name})` }))} />
              <Field label="Search a key or a text" value={search} onChange={(v) => { setSearch(v); setPage(0); }} maxLength={80} />
              <Switch label="Only texts that still show English" value={onlyMissing} onChange={(v) => { setOnlyMissing(v); setPage(0); }} />
            </Row>
            <Row gap={spacing.md}>
              <Badge tone={missing.length === 0 ? 'success' : 'warning'}>{`${rows.length - missing.length} of ${rows.length} texts have ${languageName}`}</Badge>
              <Button label={busy ? 'Working…' : `Translate all (${missing.length})`} onClick={() => { void translateAll(); }} disabled={busy || missing.length === 0 || !language} />
            </Row>
            <Muted>Translate all fills only texts that show English, 20 at a time, and never replaces a text a person wrote. Review machine texts before launch: they are marked Machine.</Muted>
          </Stack>
        ) : null}
      </Card>
      {language ? (
        <Card title={`${languageName} wording`}>
          <Table head={['Key', 'English', languageName, '']} loading={saved.loading} empty="Nothing to show."
            rows={visible.map((r) => {
              const draft = draftOf(r);
              const changed = draft.trim() !== (r.saved?.text ?? '');
              return [
                r.key,
                r.english,
                <Stack key="edit">
                  <Field label="" value={draft} onChange={(v) => setDrafts((d) => ({ ...d, [r.key]: v }))} placeholder={r.bundled ?? 'Shows English'} maxLength={500} />
                  {r.saved ? <Badge tone={r.saved.source === 'machine' ? 'warning' : 'success'}>{r.saved.source === 'machine' ? 'Machine' : 'Typed'}</Badge> : r.bundled ? <Badge tone="muted">Built in</Badge> : null}
                </Stack>,
                <Row key="act">
                  <Button label="Save" onClick={() => { void save(r); }} disabled={busy || !changed || draft.trim() === ''} />
                  {r.saved ? <Button label="Remove" variant="secondary" onClick={() => { void remove(r); }} disabled={busy} /> : null}
                </Row>,
              ];
            })} />
          <Row>
            <Button label="Back" variant="secondary" onClick={() => setPage(Math.max(0, current - 1))} disabled={current === 0} />
            <Muted>{`Page ${current + 1} of ${pages} (${shown.length} texts)`}</Muted>
            <Button label="Next" variant="secondary" onClick={() => setPage(Math.min(pages - 1, current + 1))} disabled={current >= pages - 1} />
          </Row>
        </Card>
      ) : null}
    </>
  );
};
