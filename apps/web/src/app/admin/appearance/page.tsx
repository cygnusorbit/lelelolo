"use client";
import { useState } from 'react';
import { AppearanceTabs } from '../../../components/AppearanceTabs';
import { Shell } from '../../../components/Shell';
import { Row, Select } from '../../../components/ui';
import { getClient } from '../../../lib/supabase';
import { useLoad } from '../../../lib/useLoad';
import { useStyleScope } from '../../../lib/useStyleScope';

type Country = { id: string; name: string };

/** Master: how the apps look for everyone, or for one Country (white-label franchises can override theirs on Franchise appearance). */
export default function AdminAppearance() {
  const scope = useStyleScope('platform');
  const client = getClient();
  const countries = useLoad<Country[]>(async () => (client ? client.from('countries').select('id, name:name_en').order('name_en') : { data: null, error: { message: 'not connected' } }), scope.ready);
  const [countryId, setCountryId] = useState('');
  const country = (countries.data ?? []).find((c) => c.id === countryId) ?? null;
  return (
    <Shell area="master" title="Appearance">
      {scope.ready ? (
        <>
          <Row><Select label="Who sees them" value={countryId} onChange={setCountryId} options={[{ value: '', label: 'Everyone' }, ...(countries.data ?? []).map((c) => ({ value: c.id, label: `Country: ${c.name}` }))]} /></Row>
          <AppearanceTabs key={country?.id ?? 'platform'} franchiseId={null} countryId={country?.id ?? null} scopeLabel={country?.name ?? scope.label} />
        </>
      ) : null}
    </Shell>
  );
}
