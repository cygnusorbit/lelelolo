'use client';
import { useState } from 'react';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Card, Field, Muted, Notice, Row, Select, Table } from './ui';

type CustomerRow = { id: string; display_name: string | null; phone: string | null; franchise_id: string | null; created_at: string };
type Named = { id: string; name: string };
const ALL = '';

/** Every customer account, for the Master. Only the Master opens this page; the database also limits who may read profiles. */
export const CustomerList = () => {
  const client = getClient();
  const [search, setSearch] = useState('');
  const [franchise, setFranchise] = useState<string>(ALL);
  const customers = useLoad<CustomerRow[]>(async () => (client
    ? client.from('profiles').select('id, display_name, phone, franchise_id, created_at').eq('role', 'customer').order('created_at', { ascending: false }).limit(500)
    : { data: null, error: { message: 'not connected' } }));
  const franchises = useLoad<Named[]>(async () => (client ? client.from('franchises').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }));
  const all = customers.data ?? [];
  const needle = search.trim().toLowerCase();
  const rows = all.filter((c) => (franchise === ALL || c.franchise_id === franchise)
    && (needle === '' || (c.display_name ?? '').toLowerCase().includes(needle) || (c.phone ?? '').includes(needle)));
  const nameOf = (id: string | null) => franchises.data?.find((f) => f.id === id)?.name ?? '—';

  return (
    <Card title="Customers">
      <Row>
        <Field label="Search by name or phone" value={search} onChange={setSearch} maxLength={80} />
        <Select label="Franchise" value={franchise} onChange={setFranchise} options={[{ value: ALL, label: 'All' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      </Row>
      {customers.error ? <Notice kind="error">{customers.error}</Notice> : null}
      <Muted>{customers.loading ? 'Loading…' : `Showing ${rows.length} of ${all.length} customers`}</Muted>
      <Table
        head={['Name', 'Phone', 'Franchise', 'Joined']}
        empty="No customers match."
        loading={customers.loading}
        rows={rows.map((c) => [c.display_name?.trim() || '(no name)', c.phone ?? '—', nameOf(c.franchise_id), new Date(c.created_at).toLocaleDateString('en-GB')])}
      />
    </Card>
  );
};
