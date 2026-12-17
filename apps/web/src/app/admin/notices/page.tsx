'use client';
import { useState } from 'react';
import { NoticeSender } from '../../../components/NoticeSender';
import { Shell } from '../../../components/Shell';
import { Select } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useLoad } from '../../../lib/useLoad';

type Franchise = { id: string; name: string };

/** Master: send a notice to every customer, or to one franchise's customers. */
export default function AdminNotices() {
  const client = getClient();
  const franchises = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));
  const [scope, setScope] = useState('');
  const label = scope === '' ? 'every customer' : `${(franchises.data ?? []).find((f) => f.id === scope)?.name ?? ''} customers`;
  return (
    <Shell area="master" title="Notices">
      <Select label="Who gets it" value={scope} onChange={setScope} options={[{ value: '', label: 'Every customer' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      <NoticeSender franchiseId={scope === '' ? null : scope} scopeLabel={label} />
    </Shell>
  );
}
