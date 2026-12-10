'use client';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import { spacing } from '@lelelolo/tokens';
import { Button, Card, H1, Muted, Notice } from '../components/ui';
import { homeFor } from '../lib/access';
import { useSession } from '../lib/useSession';

/** Sends people to their own page. */
export default function Home() {
  const session = useSession();
  const router = useRouter();
  useEffect(() => {
    if (session.status === 'signed_out') router.replace('/login');
    if (session.status === 'signed_in') { const home = homeFor(session.profile?.role ?? null); if (home) router.replace(home); }
  }, [session, router]);
  if (session.status === 'unconfigured') return <main style={{ padding: spacing.xl }}><Card><H1>Not connected yet</H1><Muted>Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local, then restart.</Muted></Card></main>;
  if (session.status === 'signed_in' && homeFor(session.profile?.role ?? null) === null) {
    return <main style={{ padding: spacing.xl, maxWidth: 560 }}><Card><H1>No access</H1><Notice kind="error">This website is for franchise staff and the master account. Customers and providers use the apps.</Notice><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></Card></main>;
  }
  return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
}
