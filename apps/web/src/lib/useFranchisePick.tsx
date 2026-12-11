'use client';
import { useState, type ReactNode } from 'react';
import { Select } from '../components/ui';
import { getClient } from './supabase';
import { useLoad } from './useLoad';
import { useSession } from './useSession';

type Franchise = { id: string; name: string; is_master: boolean };

/** Which franchise a page is about: staff get their own, the master picks one. The picker is ready to drop into the page. */
export const useFranchisePick = (): { role: string | null; franchiseId: string | null; picker: ReactNode } => {
  const session = useSession();
  const client = getClient();
  const role = session.status === 'signed_in' ? session.profile?.role ?? null : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<Franchise[]>(async () => (client ? client.from('franchises').select('id, name, is_master').order('name') : { data: null, error: { message: 'not connected' } }), role === 'master');
  const [picked, setPicked] = useState('');
  const franchiseId = role === 'master' ? (picked || list.data?.find((f) => !f.is_master)?.id || null) : own;
  const picker = role === 'master'
    ? <Select label="Franchise" value={franchiseId ?? ''} onChange={setPicked} options={(list.data ?? []).filter((f) => !f.is_master).map((f) => ({ value: f.id, label: f.name }))} />
    : null;
  return { role, franchiseId, picker };
};
