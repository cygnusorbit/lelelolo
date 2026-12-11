"use client";
import { useState } from 'react';
import { Shell } from '../../../components/Shell';
import { Card, H2, Muted, Notice, Select, Table } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useFranchisePick } from '../../../lib/useFranchisePick';
import { useLoad } from '../../../lib/useLoad';

type Wanted = { category_id: string | null; category_name: string | null; term: string | null; searches: number };
const DAYS = [{ value: '7', label: 'Last 7 days' }, { value: '30', label: 'Last 30 days' }, { value: '90', label: 'Last 90 days' }];

/** "Most wanted": what people looked for in the app and found nobody. No person and no place is stored, so this is by service kind only. */
export default function Demand() {
  const client = getClient();
  const { franchiseId, picker } = useFranchisePick();
  const [days, setDays] = useState('30');
  const rows = useLoad<Wanted[]>(async () => (client && franchiseId ? client.rpc('most_wanted', { p_franchise: franchiseId, p_days: Number(days) }) : { data: null, error: null }), franchiseId !== null, `${franchiseId}-${days}`);
  return (
    <Shell area="franchise" title="Most wanted services">
      {picker}
      <Select label="Period" value={days} onChange={setDays} options={DAYS} />
      <Card>
        <H2>Looked for, nobody offered</H2>
        <Muted>Recruit providers for the top lines first. Each search counts once per visit to an empty result.</Muted>
        {rows.error ? <Notice kind="error">{rows.error}</Notice> : null}
        <Table head={['Service', 'Searches']} empty="No gaps recorded yet." loading={rows.loading}
          rows={(rows.data ?? []).map((r) => [r.category_name ?? r.term ?? 'Other', String(r.searches)])} />
      </Card>
    </Shell>
  );
}
