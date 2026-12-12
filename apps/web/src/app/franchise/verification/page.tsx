'use client';
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Button, Card, Field, H2, Muted, Notice, Row, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useAction, useLoad } from '../../../lib/useLoad';

type Pending = { id: string; label: string; path: string; created_at: string; vendors: { shop_name: string } | null };

/** Provider documents waiting for a decision. Staff see their own franchise only (the database enforces it); the master sees all. */
export default function Verification() {
  const client = getClient();
  const queue = useLoad<Pending[]>(async () => (client
    ? client.from('vendor_documents').select('id, label, path, created_at, vendors(shop_name)').eq('status', 'pending').order('created_at').returns<Pending[]>()
    : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const [reasons, setReasons] = useState<Record<string, string>>({});
  const [opening, setOpening] = useState<string | null>(null);
  const [openError, setOpenError] = useState<string | null>(null);

  const open = async (id: string, path: string) => {
    if (!client) return;
    setOpening(id); setOpenError(null);
    // The files are private: a link that works for ten minutes is made for each look.
    const { data, error } = await client.storage.from('vendor-documents').createSignedUrl(path, 600);
    setOpening(null);
    if (error || !data) { setOpenError('The file could not be opened. Try again.'); return; }
    window.open(data.signedUrl, '_blank', 'noopener,noreferrer');
  };
  const decide = (id: string, approve: boolean) =>
    run(async () => (client ? client.rpc('review_vendor_document', { p_document: id, p_approve: approve, p_reason: approve ? null : (reasons[id] ?? '').trim() }) : { error: { message: 'not connected' } }),
      approve ? 'Document approved' : 'Document rejected. The provider was told why', queue.reload);

  return (
    <Shell area="franchise" title="Verification">
      <Card>
        <H2>Documents to check</H2>
        <Muted>Open each file, then approve it or reject it with a reason (3 to 200 characters) so the provider knows what to fix. When all required documents of a shop are approved, the shop gets a Verified badge.</Muted>
        {queue.error ? <Notice kind="error">{queue.error}</Notice> : null}
        {openError ? <Notice kind="error">{openError}</Notice> : null}
        {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
        <Table
          head={['Shop', 'Document', 'Sent', 'File', 'Decision']}
          empty="Nothing is waiting."
          loading={queue.loading}
          rows={(queue.data ?? []).map((d) => [
            d.vendors?.shop_name ?? '–', d.label, new Date(d.created_at).toLocaleString(),
            <Button key={`o${d.id}`} label={opening === d.id ? 'Opening…' : 'Open file'} variant="secondary" disabled={opening !== null} onClick={() => { void open(d.id, d.path); }} />,
            <Row key={`d${d.id}`}>
              <Button label="Approve" disabled={busy} onClick={() => { void decide(d.id, true); }} />
              <Field label="Reason if rejected" value={reasons[d.id] ?? ''} onChange={(v) => setReasons({ ...reasons, [d.id]: v })} maxLength={200} />
              <Button label="Reject" variant="secondary" disabled={busy || (reasons[d.id] ?? '').trim().length < 3} onClick={() => { void decide(d.id, false); }} />
            </Row>,
          ])}
        />
      </Card>
    </Shell>
  );
}
