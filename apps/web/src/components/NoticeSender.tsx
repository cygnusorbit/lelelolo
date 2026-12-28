'use client';
import { useState } from 'react';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { translationLimit } from '@lelelolo/types';
import { Button, Card, Field, Muted, Notice, Row, Table } from './ui';
import { TranslationEditor, saveExtraTexts, translateAllTexts } from './TranslationEditor';
import { tooLongProblem, type Texts } from '../lib/translationTexts';

type Sent = { id: string; title_en: string; recipients: number; created_at: string };

/**
 * Notices: a message that lands in every customer's Messages, Latest updates (and as a phone notification when they allow promotions).
 * franchiseId null: every customer (Master only). A franchise id: only that franchise's customers.
 */
export const NoticeSender = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {
  const client = getClient();
  const sent = useLoad<Sent[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const q = client.from('notices').select('id, title_en, recipients, created_at').order('created_at', { ascending: false }).limit(30);
    return franchiseId === null ? q.is('franchise_id', null) : q.eq('franchise_id', franchiseId);
  }, true, franchiseId);
  const [titleEn, setTitleEn] = useState('');
  const [bodyEn, setBodyEn] = useState('');
  const [texts, setTexts] = useState<Texts>({});
  const [translateAfter, setTranslateAfter] = useState(true);
  const [afterNote, setAfterNote] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();

  const send = async () => {
    if (!client) return;
    setProblem(null);
    if (titleEn.trim() === '') { setProblem('Write the title in English.'); return; }
    const tooLong = tooLongProblem(texts, (f) => translationLimit('notice', f)) ?? (titleEn.length > translationLimit('notice', 'title') || bodyEn.length > translationLimit('notice', 'body') ? 'Titles can be 60 characters and text 300.' : null);
    if (tooLong) { setProblem(tooLong); return; }
    if (!window.confirm(`Send this notice to ${scopeLabel} now? It cannot be taken back.`)) return;
    setAfterNote(null);
    const english = { title: titleEn.trim(), body: bodyEn.trim() };
    const snapshot = texts;
    const ok = await run(() => client.rpc('send_notice', { p_franchise: franchiseId, p_title_en: english.title, p_body_en: english.body }), 'Notice sent.', sent.reload);
    if (!ok) return;
    setTitleEn(''); setBodyEn(''); setTexts({});
    // send_notice returns the number of customers, not the notice, so the new notice is found by its title.
    const latest = client.from('notices').select('id').eq('title_en', english.title).order('created_at', { ascending: false }).limit(1);
    const found = await (franchiseId === null ? latest.is('franchise_id', null) : latest.eq('franchise_id', franchiseId));
    const id = found.data?.[0]?.id;
    if (typeof id !== 'string') { setAfterNote({ kind: 'error', text: 'The notice was sent, but its other languages could not be saved.' }); return; }
    const saveProblem = await saveExtraTexts('notice', id, snapshot);
    const translated = translateAfter ? await translateAllTexts('notice', id, franchiseId, english, snapshot) : null;
    const lines = [saveProblem, translated?.text].filter((t): t is string => typeof t === 'string');
    if (lines.length > 0) setAfterNote({ kind: saveProblem || (translated && !translated.ok) ? 'error' : 'ok', text: lines.join(' ') });
  };

  return (
    <>
      <Card title={`Send a notice to ${scopeLabel}`}>
        <Muted>It appears in the customer app under Messages, Latest updates, and as a phone notification for people who allow promotions. Write it in English, and in any other language you choose (Thai included, all optional). At most 3 notices a day for each audience.</Muted>
        <Field label="Title (English)" value={titleEn} onChange={setTitleEn} maxLength={60} />
        <Field label="Text (English, optional)" value={bodyEn} onChange={setBodyEn} maxLength={300} />
        <TranslationEditor franchiseId={franchiseId} entity="notice" itemId={null} english={{ title: titleEn, body: bodyEn }} texts={texts} onTexts={setTexts} disabled={busy} translateAfterSend={{ value: translateAfter, onChange: setTranslateAfter }} />
        {problem ? <Notice kind="error">{problem}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        {afterNote ? <Notice kind={afterNote.kind}>{afterNote.text}</Notice> : null}
        <Row><Button label={busy ? 'Sending…' : 'Send notice'} onClick={() => { void send(); }} disabled={busy} /></Row>
      </Card>
      <Card title="Sent notices">
        {sent.error ? <Notice kind="error">{sent.error}</Notice> : null}
        <Table
          head={['Sent', 'Title (English)', 'Customers reached']}
          loading={sent.loading}
          empty="Nothing sent yet."
          rows={(sent.data ?? []).map((n) => [n.created_at.slice(0, 16).replace('T', ' '), n.title_en, String(n.recipients)])}
        />
      </Card>
    </>
  );
};
