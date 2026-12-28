'use client';
import { useMemo, useState } from 'react';
import { TRANSLATION_SERVICE_NAMES, createTranslationServiceApi, type TranslationServiceRow } from '@lelelolo/supabase';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Badge, Button, Card, Field, Muted, Notice, Stack, Switch } from './ui';

/** Master: which service translates the apps' wording and messages, and its key. The key is saved encrypted, can never be read back and is used only by the server. */
export const TranslationServiceManager = () => {
  const client = getClient();
  const api = useMemo(() => (client ? createTranslationServiceApi(client) : null), [client]);
  const rows = useLoad<TranslationServiceRow[]>(async () => {
    if (!api) return { data: [], error: null };
    const r = await api.list();
    return r.ok ? { data: r.data, error: null } : { data: null, error: { message: r.message } };
  });
  const [keys, setKeys] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<Record<string, boolean>>({});
  const [models, setModels] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);

  const run = async (done: string, call: () => Promise<{ ok: boolean; message?: string }>) => {
    setBusy(true); setNote(null);
    const res = await call();
    setBusy(false);
    if (!res.ok) { setNote({ kind: 'error', text: res.message ?? 'That did not work.' }); return false; }
    await rows.reload();
    setNote({ kind: 'ok', text: done });
    return true;
  };
  const modelOf = (r: TranslationServiceRow) => models[r.service] ?? r.model;
  const saveKey = async (r: TranslationServiceRow) => {
    if (!api) return;
    const saved = await run(`Saved the ${TRANSLATION_SERVICE_NAMES[r.service]} key.`, async () => { const x = await api.saveKey(r.service, (keys[r.service] ?? '').trim()); return x.ok ? { ok: true } : { ok: false, message: x.message }; });
    if (saved) { setKeys((k) => ({ ...k, [r.service]: '' })); setEditing((e) => ({ ...e, [r.service]: false })); }
  };
  const removeKey = (r: TranslationServiceRow) => {
    if (!api) return;
    void run(`Removed the ${TRANSLATION_SERVICE_NAMES[r.service]} key.`, async () => { const x = await api.removeKey(r.service); return x.ok ? { ok: true } : { ok: false, message: x.message }; });
  };
  const choose = (r: TranslationServiceRow, model: string | null) => {
    if (!api) return;
    void run(model === null ? `${TRANSLATION_SERVICE_NAMES[r.service]} is now Active.` : `Saved the ${TRANSLATION_SERVICE_NAMES[r.service]} model.`, async () => { const x = await api.choose(r.service, model); return x.ok ? { ok: true } : { ok: false, message: x.message }; });
  };

  return (
    <>
      <Card title="Translation service">
        <Muted>Choose the service that translates the apps' wording and the messages, and paste its key. Only the Active service is used. A key is saved encrypted and is never shown again: the page shows only that a key is set and its last 4 letters. Using a service costs money on that service's own account. If no key is saved here, the old Supabase secret for Claude is used, if there is one.</Muted>
        {rows.error ? <Notice kind="error">{rows.error}</Notice> : null}
        {note ? <Notice kind={note.kind}>{note.text}</Notice> : null}
      </Card>
      {(rows.data ?? []).map((r) => {
        const model = modelOf(r);
        return (
          <Card key={r.service} title={TRANSLATION_SERVICE_NAMES[r.service]} action={r.keySet ? <Badge tone="success">{`Key set …${r.keyLast4 ?? ''}`}</Badge> : <Badge tone="warning">No key</Badge>}>
            <Stack>
              <Switch label="Active" value={r.active} onChange={(next) => { if (next) choose(r, null); }} disabled={busy || r.active} />
              {r.active && !r.keySet ? <Notice kind="info">This service is Active but has no key yet. Translation will not work until you save one.</Notice> : null}
              <Field label="Model" value={model} onChange={(v) => setModels((m) => ({ ...m, [r.service]: v }))} maxLength={80} />
              <Button label="Save model" variant="secondary" onClick={() => choose(r, model.trim())} disabled={busy || model.trim() === '' || model.trim() === r.model} />
              <div
                style={{ display: 'flex', flexDirection: 'column' }}
                onFocus={() => { if (r.keySet) setEditing((e) => ({ ...e, [r.service]: true })); }}
                onBlur={() => { if ((keys[r.service] ?? '').trim() === '') setEditing((e) => ({ ...e, [r.service]: false })); }}
              >
                <Field
                  label="Key"
                  type={r.keySet && !editing[r.service] ? 'text' : 'password'}
                  value={r.keySet && !editing[r.service] ? `${'•'.repeat(12)}${r.keyLast4 ?? ''}` : (keys[r.service] ?? '')}
                  onChange={(v) => setKeys((k) => ({ ...k, [r.service]: v }))}
                  maxLength={255}
                />
              </div>
              <Button label="Save key" onClick={() => { void saveKey(r); }} disabled={busy || (keys[r.service] ?? '').trim() === ''} />
              {r.keySet ? <Button label="Remove key" variant="secondary" onClick={() => removeKey(r)} disabled={busy} /> : null}
            </Stack>
          </Card>
        );
      })}
    </>
  );
};
