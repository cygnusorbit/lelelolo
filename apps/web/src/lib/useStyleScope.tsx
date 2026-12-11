'use client';
import { useState, type ReactNode } from 'react';
import { Notice, Select } from '../components/ui';
import { getClient } from './supabase';
import { useLoad } from './useLoad';
import { useSession } from './useSession';

type FranchiseRow = { id: string; name: string; plan: 'standard' | 'white_label' };
export type StyleScope = { ready: boolean; franchiseId: string | null; label: string; picker: ReactNode; blocked: ReactNode };

/**
 * Which colours/widgets a page edits. 'platform': the Master edits what everyone sees (franchise null).
 * 'franchise': a white-label franchise's own; the Master picks one, franchise staff get their own. Standard franchises use the platform's.
 */
export const useStyleScope = (area: 'platform' | 'franchise'): StyleScope => {
  const session = useSession();
  const client = getClient();
  const role = session.status === 'signed_in' ? session.profile?.role ?? null : null;
  const own = session.status === 'signed_in' ? session.profile?.franchise_id ?? null : null;
  const list = useLoad<FranchiseRow[]>(async () => (client ? client.from('franchises').select('id, name, plan').eq('is_master', false).order('name') : { data: null, error: { message: 'not connected' } }), area === 'franchise' && role !== null, role);
  const [picked, setPicked] = useState('');

  if (area === 'platform') return { ready: role === 'master', franchiseId: null, label: 'Platform (every customer and provider)', picker: null, blocked: null };

  const whiteLabel = (list.data ?? []).filter((f) => f.plan === 'white_label');
  const franchiseId = role === 'master' ? (picked || whiteLabel[0]?.id || null) : own;
  const current = (list.data ?? []).find((f) => f.id === franchiseId) ?? null;
  const picker = role === 'master' && whiteLabel.length > 0
    ? <Select label="White-label franchise" value={franchiseId ?? ''} onChange={setPicked} options={whiteLabel.map((f) => ({ value: f.id, label: f.name }))} />
    : null;
  let blocked: ReactNode = null;
  if (list.loading) blocked = <Notice kind="info">Loading…</Notice>;
  else if (list.error) blocked = <Notice kind="error">{list.error}</Notice>;
  else if (role === 'master' && whiteLabel.length === 0) blocked = <Notice kind="info">No franchise is on the white-label plan yet. Standard franchises use the platform colours and widgets (Master: Appearance and Home widgets).</Notice>;
  else if (current && current.plan !== 'white_label') blocked = <Notice kind="info">Your franchise uses the platform colours and widgets. Franchises on the white-label plan can set their own.</Notice>;
  return { ready: blocked === null && franchiseId !== null, franchiseId, label: current?.name ?? '', picker, blocked };
};
