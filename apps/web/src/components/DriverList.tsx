'use client';
import { useState } from 'react';
import { getClient } from '../lib/supabase';
import { useLoad } from '../lib/useLoad';
import { Card, Field, Muted, Notice, Row, Select, Table } from './ui';

type DriverRow = {
  driver_id: string; name: string | null; phone: string | null; franchise_id: string | null; vendor_id: string; shop_name: string;
  joined_at: string; jobs_active: number; jobs_done: number;
};
type Named = { id: string; name: string };
const ALL = '';

/** Every driver on any vendor's Team, for the Master (read only: vendors invite and remove their own drivers). The database function admin_drivers answers the Master only. */
export const DriverList = () => {
  const client = getClient();
  const [search, setSearch] = useState('');
  const [franchise, setFranchise] = useState<string>(ALL);
  const drivers = useLoad<DriverRow[]>(async () => (client ? client.rpc('admin_drivers') : { data: null, error: { message: 'not connected' } }));
  const franchises = useLoad<Named[]>(async () => (client ? client.from('franchises').select('id, name').order('name') : { data: null, error: { message: 'not connected' } }));
  const all = drivers.data ?? [];
  const needle = search.trim().toLowerCase();
  const rows = all.filter((d) => (franchise === ALL || d.franchise_id === franchise)
    && (needle === '' || (d.name ?? '').toLowerCase().includes(needle) || (d.phone ?? '').includes(needle) || d.shop_name.toLowerCase().includes(needle)));
  const nameOf = (id: string | null) => franchises.data?.find((f) => f.id === id)?.name ?? '—';

  return (
    <Card title="Drivers">
      <Muted>Drivers who joined a vendor's Team. Each driver works for one vendor and sees only the jobs that vendor assigns. Vendors invite and remove their own drivers.</Muted>
      <Row>
        <Field label="Search by name, phone or vendor" value={search} onChange={setSearch} maxLength={80} />
        <Select label="Franchise" value={franchise} onChange={setFranchise} options={[{ value: ALL, label: 'All' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      </Row>
      {drivers.error ? <Notice kind="error">{drivers.error}</Notice> : null}
      <Muted>{drivers.loading ? 'Loading…' : `Showing ${rows.length} of ${all.length} drivers`}</Muted>
      <Table
        head={['Name', 'Phone', 'Vendor', 'Franchise', 'Joined', 'Open jobs', 'Finished jobs']}
        empty="No drivers match."
        loading={drivers.loading}
        rows={rows.map((d) => [d.name?.trim() || '(no name)', d.phone ?? '—', d.shop_name.trim() || '(no shop name)', nameOf(d.franchise_id), new Date(d.joined_at).toLocaleDateString('en-GB'), d.jobs_active, d.jobs_done])}
      />
    </Card>
  );
};
