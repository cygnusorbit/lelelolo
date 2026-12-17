'use client';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import { sizes, spacing } from '@lelelolo/tokens';
import { Button, Card, H1, Muted, Notice } from '../components/ui';
import { homeFor } from '../lib/access';
import { getClient } from '../lib/supabase';
import { useSession } from '../lib/useSession';

/** Sends people to their own page: staff and the Master to their dashboards, affiliates (any account that applied) to the affiliate page. */
export default function Home() {
  const session = useSession();
  const router = useRouter();
  const [affiliate, setAffiliate] = useState<boolean | null>(null);
  const home = session.status === 'signed_in' ? homeFor(session.profile?.role ?? null) : null;
  useEffect(() => {
    if (session.status === 'signed_out') router.replace('/login');
    if (session.status !== 'signed_in') return;
    if (home) { router.replace(home); return; }
    const client = getClient();
    if (!client) { setAffiliate(false); return; }
    void client.rpc('my_affiliate').then(({ data, error }) => {
      const isAffiliate = !error && typeof data === 'object' && data !== null && Reflect.get(data, 'status') !== 'none';
      if (isAffiliate) router.replace('/affiliate'); else setAffiliate(false);
    });
  }, [session.status, home, router]);
  if (session.status === 'unconfigured') return <main style={{ padding: spacing.xl }}><Card><H1>Not connected yet</H1><Muted>Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local, then restart.</Muted></Card></main>;
  if (session.status === 'signed_in' && home === null && affiliate === false) {
    return <main style={{ padding: spacing.xl, maxWidth: sizes.pageNarrow }}><Card><H1>No access</H1><Notice kind="error">This website is for franchise staff, the master account and affiliates. Customers and vendors use the apps.</Notice><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></Card></main>;
  }
  return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
}
