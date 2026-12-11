'use client';
import { useCallback, useEffect, useState } from 'react';
import { getClient } from './supabase';
import type { Role } from './access';

export type Profile = { id: string; role: Role; franchise_id: string | null; display_name: string | null };
export type SessionState =
  | { status: 'loading' }
  | { status: 'unconfigured' }
  | { status: 'signed_out' }
  | { status: 'signed_in'; profile: Profile | null };

/** Who is signed in and what their profile says. The profile comes from the database, never from the page. */
export const useSession = (): SessionState & { signOut: () => Promise<void> } => {
  const [state, setState] = useState<SessionState>({ status: 'loading' });
  useEffect(() => {
    const client = getClient();
    if (!client) { setState({ status: 'unconfigured' }); return undefined; }
    let alive = true;
    const load = async (userId: string | null) => {
      if (!userId) { if (alive) setState({ status: 'signed_out' }); return; }
      const { data } = await client.from('profiles').select('id, role, franchise_id, display_name').eq('id', userId).maybeSingle();
      if (alive) setState({ status: 'signed_in', profile: (data as Profile | null) ?? null });
    };
    void client.auth.getSession().then(({ data }) => load(data.session?.user.id ?? null));
    const { data: sub } = client.auth.onAuthStateChange((_event, session) => { void load(session?.user.id ?? null); });
    return () => { alive = false; sub.subscription.unsubscribe(); };
  }, []);
  // Only this browser: Supabase's default would also sign the person out of the apps on their phone.
  const signOut = useCallback(async () => { await getClient()?.auth.signOut({ scope: 'local' }); }, []);
  return { ...state, signOut };
};
