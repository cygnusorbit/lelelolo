'use client';
import { useState } from 'react';
import { Stats } from '../../components/Stats';
import { Shell } from '../../components/Shell';
import { Card, Muted, Select } from '../../components/ui';
import { VendorQueue } from '../../components/VendorQueue';
import { getClient } from '../../lib/supabase';
import { useLoad } from '../../lib/useLoad';
import { useSession } from '../../lib/useSession';

type Franchise = { id: string; name: string; is_master: boolean };

/** Lean franchise dashboard: numbers and provider approval. Staff see their own franchise; the master can pick one. */
export default function FranchisePage() {
  const session = useSession();
  const client = getClient();
  const role = session.status === 'signed_in' ? session.profile?.role : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name, is_master').order('name') : { data: null, error: { message: 'not connected' } }), role === 'master');
  const [picked, setPicked] = useState<string>('');
  const [changes, setChanges] = useState(0);
  const franchiseId = role === 'master' ? (picked || list.data?.find((f) => !f.is_master)?.id || null) : own;

  return (
    <Shell area="franchise" title="My franchise">
      {role === 'master' ? <Select label="Franchise" value={franchiseId ?? ''} onChange={setPicked} options={(list.data ?? []).filter((f) => !f.is_master).map((f) => ({ value: f.id, label: f.name }))} /> : null}
      {franchiseId ? (
        <>
          <Stats key={franchiseId} franchiseId={franchiseId} refreshKey={changes} />
          <VendorQueue key={`q-${franchiseId}`} franchiseId={franchiseId} onChanged={() => setChanges((n) => n + 1)} />
        </>
      ) : <Card><Muted>No franchise is linked to this account yet.</Muted></Card>}
    </Shell>
  );
}
