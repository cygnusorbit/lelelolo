'use client';
import { useState } from 'react';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, Field, Muted, Notice, Row, Table } from './ui';

type Sent = { id: string; title_en: string; title_th: string; recipients: number; created_at: string };

/**
 * Notices: a message that lands in every customer's Messages, Latest updates (and as a phone notification when they allow promotions).
 * franchiseId null: every customer (Master only). A franchise id: only that franchise's customers.
 */
export const NoticeSender = ({ franchiseId, scopeLabel }: { franchiseId: string | null; scopeLabel: string }) => {
  const client = getClient();
  const sent = useLoad<Sent[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const q = client.from('notices').select('id, title_en, title_th, recipients, created_at').order('created_at', { ascending: false }).limit(30);
    return franchiseId === null ? q.is('franchise_id', null) : q.eq('franchise_id', franchiseId);
  }, true, franchiseId);
  const [titleEn, setTitleEn] = useState('');
  const [titleTh, setTitleTh] = useState('');
  const [bodyEn, setBodyEn] = useState('');
  const [bodyTh, setBodyTh] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  const { busy, message, run } = useAction();

  const send = async () => {
    if (!client) return;
    setProblem(null);
    if (titleEn.trim() === '' || titleTh.trim() === '') { setProblem('Write the title in English and in Thai.'); return; }
    if (titleEn.length > 60 || titleTh.length > 60 || bodyEn.length > 300 || bodyTh.length > 300) { setProblem('Titles can be 60 characters and text 300.'); return; }
    if (!window.confirm(`Send this notice to ${scopeLabel} now? It cannot be taken back.`)) return;
    const ok = await run(() => client.rpc('send_notice', { p_franchise: franchiseId, p_title_en: titleEn.trim(), p_title_th: titleTh.trim(), p_body_en: bodyEn.trim(), p_body_th: bodyTh.trim() }), 'Notice sent.', sent.reload);
    if (ok) { setTitleEn(''); setTitleTh(''); setBodyEn(''); setBodyTh(''); }
  };

  return (
    <>
      <Card title={`Send a notice to ${scopeLabel}`}>
        <Muted>It appears in the customer app under Messages, Latest updates, and as a phone notification for people who allow promotions. Write it in both languages. At most 3 notices a day for each audience.</Muted>
        <Field label="Title (English)" value={titleEn} onChange={setTitleEn} maxLength={60} />
        <Field label="Title (Thai)" value={titleTh} onChange={setTitleTh} maxLength={60} />
        <Field label="Text (English, optional)" value={bodyEn} onChange={setBodyEn} maxLength={300} />
        <Field label="Text (Thai, optional)" value={bodyTh} onChange={setBodyTh} maxLength={300} />
        {problem ? <Notice kind="error">{problem}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Row><Button label={busy ? 'Sending…' : 'Send notice'} onClick={() => { void send(); }} disabled={busy} /></Row>
      </Card>
      <Card title="Sent notices">
        {sent.error ? <Notice kind="error">{sent.error}</Notice> : null}
        <Table
          head={['Sent', 'Title (English / Thai)', 'Customers reached']}
          loading={sent.loading}
          empty="Nothing sent yet."
          rows={(sent.data ?? []).map((n) => [n.created_at.slice(0, 16).replace('T', ' '), `${n.title_en} / ${n.title_th}`, String(n.recipients)])}
        />
      </Card>
    </>
  );
};
