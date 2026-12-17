'use client';
import { useState } from 'react';
import { spacing, textStyles } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { themeVar } from '../lib/webTheme';
import { useAction, useLoad } from '../lib/useLoad';
import { Modal } from './Modal';
import { Badge, Button, Card, Field, Muted, Notice, Row, Select, Switch, Table, type Tone } from './ui';
import { VENDOR_STATUSES } from './VendorQueue';

type Status = 'draft' | 'pending' | 'approved' | 'rejected';
type VendorRow = {
  id: string; franchise_id: string; shop_name: string; category_id: string | null; approval_status: Status; published: boolean; online: boolean;
  verified: boolean; pro_until: string | null; founding_at: string | null; last_seen_at: string | null; created_at: string;
  description: string | null; address: string | null; comes_to_you: boolean | null;
};
type Named = { id: string; name: string };

const TONE: Readonly<Record<Status, Tone>> = { approved: 'success', pending: 'warning', rejected: 'danger', draft: 'muted' };
const ALL = '';
const date = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString('en-GB') : '—');
const dateTime = (iso: string | null) => (iso ? new Date(iso).toLocaleString('en-GB') : '—');
const yesNo = (v: boolean | null) => (v ? 'Yes' : 'No');

/** Every vendor on the platform, for the Master: find one, see how it stands, approve or reject. Franchise staff use the Vendors group of the franchise menu. */
export const VendorList = () => {
  const client = getClient();
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState<string>(ALL);
  const [franchise, setFranchise] = useState<string>(ALL);
  const [category, setCategory] = useState<string>(ALL);
  const [onlineOnly, setOnlineOnly] = useState(false);
  const [openId, setOpenId] = useState<string | null>(null);
  const vendors = useLoad<VendorRow[]>(async () => (client
    ? client.from('vendors').select('id, franchise_id, shop_name, category_id, approval_status, published, online, verified, pro_until, founding_at, last_seen_at, created_at, description, address, comes_to_you').order('created_at', { ascending: false }).limit(500)
    : { data: null, error: { message: 'not connected' } }));
  const franchises = useLoad<Named[]>(async () => (client ? client.from('franchises').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }));
  const categories = useLoad<Named[]>(async () => (client ? client.from('categories').select('id, name').order('sort_order') : { data: null, error: { message: 'not connected' } }));
  const { busy, message, run } = useAction();

  const nameOf = (list: Named[] | null, id: string | null) => list?.find((x) => x.id === id)?.name ?? '—';
  const all = vendors.data ?? [];
  const needle = search.trim().toLowerCase();
  const rows = all.filter((v) => (status === ALL || v.approval_status === status) && (franchise === ALL || v.franchise_id === franchise)
    && (category === ALL || v.category_id === category) && (!onlineOnly || v.online) && (needle === '' || v.shop_name.toLowerCase().includes(needle)));
  const open = all.find((v) => v.id === openId) ?? null;
  const statusLabel = (s: Status) => VENDOR_STATUSES.find((x) => x.value === s)?.label ?? s;

  const decide = (id: string, to: 'approved' | 'rejected') =>
    run(async () => (client ? client.from('vendors').update({ approval_status: to }).eq('id', id) : { error: { message: 'not connected' } }), to === 'approved' ? 'Approved' : 'Rejected', async () => { await vendors.reload(); });

  const fact = (label: string, value: string) => (
    <div key={label} style={{ display: 'contents' }}>
      <span style={{ ...textStyles.label, color: themeVar.muted }}>{label}</span>
      <span style={{ ...textStyles.body, color: themeVar.text, overflowWrap: 'anywhere' }}>{value}</span>
    </div>
  );

  return (
    <Card title="Vendors">
      <Row>
        <Field label="Search by shop name" value={search} onChange={setSearch} maxLength={80} />
        <Select label="Status" value={status} onChange={setStatus} options={[{ value: ALL, label: 'All' }, ...VENDOR_STATUSES]} />
        <Select label="Franchise" value={franchise} onChange={setFranchise} options={[{ value: ALL, label: 'All' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
        <Select label="Category" value={category} onChange={setCategory} options={[{ value: ALL, label: 'All' }, ...(categories.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} />
        <Switch label="Online now" value={onlineOnly} onChange={setOnlineOnly} />
      </Row>
      {vendors.error ? <Notice kind="error">{vendors.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      <Muted>{vendors.loading ? 'Loading…' : `Showing ${rows.length} of ${all.length} vendors`}</Muted>
      <Table
        head={['Shop', 'Franchise', 'Category', 'Status', 'Online', 'Verified', 'Pro until', 'Joined', '']}
        empty="No vendors match."
        loading={vendors.loading}
        rows={rows.map((v) => [
          v.shop_name || '(no name)', nameOf(franchises.data, v.franchise_id), nameOf(categories.data, v.category_id),
          <Badge key="s" tone={TONE[v.approval_status]}>{statusLabel(v.approval_status)}</Badge>,
          <Badge key="o" tone={v.online ? 'success' : 'muted'}>{yesNo(v.online)}</Badge>,
          <Badge key="v" tone={v.verified ? 'success' : 'muted'}>{yesNo(v.verified)}</Badge>,
          date(v.pro_until), date(v.created_at),
          <Button key={v.id} label="Details" variant="secondary" onClick={() => setOpenId(v.id)} />,
        ])}
      />
      {open ? (
        <Modal title={open.shop_name || '(no name)'} onClose={() => setOpenId(null)}>
          <div style={{ display: 'grid', gridTemplateColumns: 'max-content 1fr', columnGap: spacing.lg, rowGap: spacing.sm }}>
            {fact('Status', statusLabel(open.approval_status))}
            {fact('Franchise', nameOf(franchises.data, open.franchise_id))}
            {fact('Category', nameOf(categories.data, open.category_id))}
            {fact('Online now', yesNo(open.online))}
            {fact('Published', yesNo(open.published))}
            {fact('Verified', yesNo(open.verified))}
            {fact('Pro until', date(open.pro_until))}
            {fact('Founding vendor since', date(open.founding_at))}
            {fact('Last seen', dateTime(open.last_seen_at))}
            {fact('Joined', dateTime(open.created_at))}
            {fact('Address', open.address?.trim() || '—')}
            {fact('Comes to the customer', yesNo(open.comes_to_you))}
            {fact('Description', open.description?.trim() || '—')}
          </div>
          {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
          <Row>
            {open.approval_status !== 'approved' ? <Button label="Approve" disabled={busy || open.approval_status === 'draft'} onClick={() => { void decide(open.id, 'approved'); }} /> : null}
            {open.approval_status !== 'rejected' ? <Button label="Reject" variant="secondary" disabled={busy || open.approval_status === 'draft'} onClick={() => { void decide(open.id, 'rejected'); }} /> : null}
            <Button label="Close" variant="secondary" onClick={() => setOpenId(null)} />
          </Row>
          {open.approval_status === 'draft' ? <Muted>This vendor has not sent the shop for approval yet.</Muted> : null}
        </Modal>
      ) : null}
    </Card>
  );
};
