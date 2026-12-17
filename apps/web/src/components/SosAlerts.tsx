'use client';
import { useState } from 'react';
import type { SosAlertRow } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Badge, Button, Card, Field, Muted, Notice, Row, Switch, Table } from './ui';

type Person = { id: string; display_name: string | null; phone: string | null };
const when = (iso: string) => new Date(iso).toLocaleString();

/**
 * SOS alerts from the apps' Safety Centre. The database shows the Master every alert and franchise staff their own franchise's.
 * Call the person first; close the alert with a short note of what was done.
 */
export const SosAlerts = () => {
  const client = getClient();
  const none = { data: null, error: { message: 'not connected' } };
  const [showClosed, setShowClosed] = useState(false);
  const alerts = useLoad<SosAlertRow[]>(async () => {
    if (!client) return none;
    const q = client.from('sos_alerts').select('id, user_id, franchise_id, order_id, lat, lng, status, note, created_at, handled_at').order('created_at', { ascending: false }).limit(200);
    return showClosed ? q : q.eq('status', 'open');
  }, true, showClosed);
  const ids = (alerts.data ?? []).map((a) => a.user_id);
  const people = useLoad<Person[]>(async () => (client && ids.length > 0 ? client.from('profiles').select('id, display_name, phone').in('id', ids) : { data: [], error: null }), true, ids.join(','));
  const [notes, setNotes] = useState<Record<string, string>>({});
  const { busy, message, run } = useAction();
  const who = (id: string) => { const p = (people.data ?? []).find((x) => x.id === id); return p ? `${p.display_name ?? 'No name'} ${p.phone ?? ''}`.trim() : 'Unknown'; };
  const close = (id: string) => { if (client) void run(() => client.rpc('close_sos', { p_id: id, p_note: notes[id] ?? '' }), 'Alert closed.', alerts.reload); };
  return (
    <Card title="SOS alerts">
      <Muted>Someone pressed SOS in the app&apos;s Safety Centre. The app also offers them the police and ambulance numbers and a text to their emergency contacts. Call the person, then close the alert with a note.</Muted>
      <Switch label="Show closed alerts too" value={showClosed} onChange={setShowClosed} />
      <Row><Button label="Refresh" variant="secondary" onClick={() => { void alerts.reload(); }} disabled={busy} /></Row>
      {alerts.error ? <Notice kind="error">{alerts.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Table
        head={['When', 'Person', 'Where', 'Order', 'Status', 'Note', '']}
        loading={alerts.loading}
        empty={showClosed ? 'No alerts.' : 'No open alerts.'}
        rows={(alerts.data ?? []).map((a) => [
          when(a.created_at), who(a.user_id),
          a.lat !== null && a.lng !== null ? <a key="map" href={`https://maps.google.com/?q=${a.lat},${a.lng}`} target="_blank" rel="noreferrer">Map</a> : 'Not shared',
          a.order_id ? a.order_id.slice(0, 8) : '', a.status === 'open' ? <Badge key="status" tone="danger">Open</Badge> : <Badge key="status" tone="muted">{`Closed ${a.handled_at ? when(a.handled_at) : ''}`}</Badge>,
          a.status === 'open' ? <Field key="note" label="Note" value={notes[a.id] ?? ''} onChange={(v) => setNotes((n) => ({ ...n, [a.id]: v }))} maxLength={500} /> : a.note ?? '',
          a.status === 'open' ? <Button key="close" label="Close alert" onClick={() => close(a.id)} disabled={busy} /> : '',
        ])}
      />
    </Card>
  );
};
