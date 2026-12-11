'use client';
import { useState } from 'react';
import { PromoEditor } from '../../../components/PromoEditor';
import { Shell } from '../../../components/Shell';
import { Select } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useLoad } from '../../../lib/useLoad';

type Franchise = { id: string; name: string };

/** Master: promo cards for everyone, or for one franchise's customers. */
export default function AdminPromos() {
  const client = getClient();
  const franchises = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }));
  const [scope, setScope] = useState('');
  const label = scope === '' ? 'everyone' : (franchises.data ?? []).find((f) => f.id === scope)?.name ?? '';
  return (
    <Shell area="master" title="Promos">
      <Select label="Who sees them" value={scope} onChange={setScope} options={[{ value: '', label: 'Everyone' }, ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      <PromoEditor franchiseId={scope === '' ? null : scope} scopeLabel={label} />
    </Shell>
  );
}
