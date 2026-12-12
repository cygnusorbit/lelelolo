'use client';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, type ReactNode } from 'react';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { canOpen, homeFor, type Area } from '../lib/access';
import { useSession } from '../lib/useSession';
import { Button, Card, H1, Muted, Notice, Stack } from './ui';

const NAV: readonly { href: string; label: string; area: Area }[] = [
  { href: '/admin', label: 'Overview', area: 'master' },
  { href: '/admin/franchises', label: 'Franchises and staff', area: 'master' },
  { href: '/admin/categories', label: 'Categories', area: 'master' },
  { href: '/admin/rewards', label: 'Rewards', area: 'master' },
  { href: '/admin/fees', label: 'Fee plans', area: 'master' },
  { href: '/admin/affiliates', label: 'Affiliates', area: 'master' },
  { href: '/admin/appearance', label: 'Appearance', area: 'master' },
  { href: '/admin/widgets', label: 'Home widgets', area: 'master' },
  { href: '/admin/promos', label: 'Promos', area: 'master' },
  { href: '/admin/safety', label: 'Safety and help', area: 'master' },
  { href: '/admin/dispatch', label: 'Request now and reminders', area: 'master' },
  { href: '/admin/territories', label: 'Territories and plans', area: 'master' },
  { href: '/admin/plans', label: 'Pro and plans', area: 'master' },
  { href: '/admin/billing', label: 'Billing report', area: 'master' },
  { href: '/admin/beta', label: 'Beta', area: 'master' },
  { href: '/admin/campaigns', label: 'Invitation campaigns', area: 'master' },
  { href: '/franchise', label: 'My franchise', area: 'franchise' },
  { href: '/franchise/pro', label: 'Providers and Pro', area: 'franchise' },
  { href: '/franchise/billing', label: 'Plan and billing', area: 'franchise' },
  { href: '/franchise/verification', label: 'Verification', area: 'franchise' },
  { href: '/franchise/reviews', label: 'Reviews', area: 'franchise' },
  { href: '/franchise/moderation', label: 'Moderation', area: 'franchise' },
  { href: '/franchise/demand', label: 'Most wanted', area: 'franchise' },
  { href: '/franchise/rules', label: 'Order rules', area: 'franchise' },
  { href: '/franchise/appearance', label: 'Franchise appearance', area: 'franchise' },
  { href: '/franchise/brand', label: 'Brand and LINE', area: 'franchise' },
  { href: '/franchise/campaigns', label: 'Invitation campaigns', area: 'franchise' },
  { href: '/franchise/widgets', label: 'Franchise widgets', area: 'franchise' },
  { href: '/franchise/promos', label: 'Franchise promos', area: 'franchise' },
  { href: '/franchise/safety', label: 'Safety (SOS)', area: 'franchise' },
];

/** Page frame with navigation. Sends signed-out people to sign-in and shows a plain message to anyone without access. */
export const Shell = ({ area, title, children }: { area: Area; title: string; children: ReactNode }) => {
  const session = useSession();
  const router = useRouter();
  useEffect(() => { if (session.status === 'signed_out') router.replace('/login'); }, [session.status, router]);

  if (session.status === 'loading' || session.status === 'signed_out') return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
  if (session.status === 'unconfigured') return <main style={{ padding: spacing.xl, maxWidth: 560 }}><Card><H1>Not connected yet</H1><Muted>Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local (see apps/web/.env.example), then restart the website.</Muted></Card></main>;

  const role = session.profile?.role ?? null;
  if (!canOpen(role, area)) {
    const home = homeFor(role);
    return (
      <main style={{ padding: spacing.xl, maxWidth: 560 }}>
        <Card>
          <H1>No access</H1>
          <Notice kind="error">{role === null ? 'Your account has no profile yet.' : 'This account does not have access to this page.'}</Notice>
          <Stack gap={spacing.sm}>
            {home ? <Link href={home}>Go to your page</Link> : <Muted>The website is for franchise staff and the master account. Customers and providers use the apps.</Muted>}
            <Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} />
          </Stack>
        </Card>
      </main>
    );
  }

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', minHeight: '100vh' }}>
      <nav aria-label="Main" style={{ width: 220, flexShrink: 0, padding: spacing.lg, borderRight: `${sizes.borderThin}px solid ${colors.border}`, background: colors.surface, display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
        <strong style={{ fontSize: fontSizes.title, color: colors.primaryInk }}>Lelelolo</strong>
        <span style={{ fontSize: fontSizes.caption, color: colors.textMuted, marginBottom: spacing.md }}>Beta · {role === 'master' ? 'Master admin' : 'Franchise'}</span>
        {NAV.filter((n) => canOpen(role, n.area)).map((n) => (
          <Link key={n.href} href={n.href} style={{ padding: `${spacing.sm}px ${spacing.md}px`, borderRadius: radius.md, color: colors.text, textDecoration: 'none', fontSize: fontSizes.body }}>{n.label}</Link>
        ))}
        <div style={{ marginTop: spacing.lg }}><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></div>
      </nav>
      <main style={{ flex: 1, minWidth: 280, padding: spacing.xl, display: 'flex', flexDirection: 'column', gap: spacing.lg }}>
        <H1>{title}</H1>
        {children}
      </main>
    </div>
  );
};
