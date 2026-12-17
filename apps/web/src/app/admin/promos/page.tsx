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
  const countries = useLoad<Franchise[]>(async () => (client ? client.from('countries').select('id, name:name_en').order('name_en') : { data: null, error: { message: 'not connected' } }));
  const [scope, setScope] = useState('');
  // Scope values: '' everyone, 'c:<country id>' one country, otherwise a franchise id.
  const isCountry = scope.startsWith('c:');
  const label = scope === '' ? 'everyone' : isCountry ? `customers in ${(countries.data ?? []).find((c) => `c:${c.id}` === scope)?.name ?? ''}` : (franchises.data ?? []).find((f) => f.id === scope)?.name ?? '';
  return (
    <Shell area="master" title="Promos">
      <Select label="Who sees them" value={scope} onChange={setScope} options={[{ value: '', label: 'Everyone' }, ...(countries.data ?? []).map((c) => ({ value: `c:${c.id}`, label: `Country: ${c.name}` })), ...(franchises.data ?? []).map((f) => ({ value: f.id, label: f.name }))]} />
      <PromoEditor franchiseId={scope === '' || isCountry ? null : scope} countryId={isCountry ? scope.slice(2) : null} scopeLabel={label} />
    </Shell>
  );
}
