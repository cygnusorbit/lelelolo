'use client';
import { useState } from 'react';
import { spacing } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { useAction, useLoad } from '../lib/useLoad';
import { Button, Card, H2, Notice, Row, Select, Table } from './ui';

type VendorRow = { id: string; franchise_id: string; shop_name: string; approval_status: 'draft' | 'pending' | 'approved' | 'rejected'; online: boolean; category_id: string | null; created_at: string };
type Category = { id: string; name: string };

const FILTERS = [
  { value: 'pending', label: 'Waiting for approval' }, { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' }, { value: 'draft', label: 'Not sent yet' },
] as const;

/** Providers of one franchise (or all, for the master). Approve or reject; the database checks that you may. */
export const VendorQueue = ({ franchiseId, onChanged }: { franchiseId: string | null; onChanged?: () => void }) => {
  const client = getClient();
  const [filter, setFilter] = useState<VendorRow['approval_status']>('pending');
  const { data, error, loading, reload } = useLoad<VendorRow[]>(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    let q = client.from('vendors').select('id, franchise_id, shop_name, approval_status, online, category_id, created_at').order('created_at', { ascending: false }).limit(200);
    if (franchiseId) q = q.eq('franchise_id', franchiseId);
    return q;
  });
  const cats = useLoad<Category[]>(async () => (client ? client.from('categories').select('id, name') : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();
  const nameOf = (id: string | null) => cats.data?.find((c) => c.id === id)?.name ?? '—';
  const rows = (data ?? []).filter((v) => v.approval_status === filter);

  const decide = (id: string, to: 'approved' | 'rejected') =>
    run(async () => (client ? client.from('vendors').update({ approval_status: to }).eq('id', id) : { error: { message: 'not connected' } }), to === 'approved' ? 'Approved' : 'Rejected', async () => { await reload(); onChanged?.(); });

  return (
    <Card>
      <H2>Providers</H2>
      <Row><Select label="Show" value={filter} onChange={(v) => setFilter(v as VendorRow['approval_status'])} options={FILTERS} /></Row>
      {error ? <Notice kind="error">{error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Table
        head={['Shop', 'Category', 'Online', 'Sent', '']}
        empty="No providers here."
        loading={loading}
        rows={rows.map((v) => [
          v.shop_name || '(no name)', nameOf(v.category_id), v.online ? 'Yes' : 'No', new Date(v.created_at).toLocaleDateString('en-GB'),
          <div key={v.id} style={{ display: 'flex', gap: spacing.sm }}>
            {v.approval_status !== 'approved' ? <Button label="Approve" disabled={busy || v.approval_status === 'draft'} onClick={() => { void decide(v.id, 'approved'); }} /> : null}
            {v.approval_status !== 'rejected' ? <Button label="Reject" variant="secondary" disabled={busy || v.approval_status === 'draft'} onClick={() => { void decide(v.id, 'rejected'); }} /> : null}
          </div>,
        ])}
      />
    </Card>
  );
};
