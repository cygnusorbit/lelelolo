'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useState, type ReactNode } from 'react';
import { colors, minHitArea, radius, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { canOpen, homeFor, type Area } from '../lib/access';
import { COLLAPSED_KEY, activeHref, groupNav, parseCollapsed } from '../lib/nav';
import { useSession } from '../lib/useSession';
import { Button, Card, H1, Muted, Notice, Stack } from './ui';

/** The menu: links in groups. A group's name is a button that folds its links away; what is folded is remembered in this browser. */
const NavMenu = ({ role }: { role: Parameters<typeof groupNav>[0] }) => {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState<string[]>([]);
  useEffect(() => { try { setCollapsed(parseCollapsed(window.localStorage.getItem(COLLAPSED_KEY))); } catch { /* storage blocked: nothing is remembered */ } }, []);
  const toggle = (key: string) => setCollapsed((list) => {
    const next = list.includes(key) ? list.filter((k) => k !== key) : [...list, key];
    try { window.localStorage.setItem(COLLAPSED_KEY, JSON.stringify(next)); } catch { /* storage blocked: still folds for this visit */ }
    return next;
  });
  const current = activeHref(pathname);
  return (
    <>
      {/* A mouse click leaves no focus box; keyboard users still get the browser's focus ring. Browsers that do not know :focus-visible ignore this rule and keep the ring. */}
      <style>{'.nav-group-btn:focus:not(:focus-visible){outline:none}'}</style>
      {groupNav(role).map((g) => {
        const open = !collapsed.includes(g.key);
        const holdsCurrent = g.items.some((i) => i.href === current);
        const listId = `nav-${g.key.replace(/[^a-z0-9]+/gi, '-')}`;
        return (
          <div key={g.key} style={{ display: 'flex', flexDirection: 'column' }}>
            <button
              type="button" className="nav-group-btn" aria-expanded={open} aria-controls={listId} onClick={() => toggle(g.key)}
              style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: spacing.sm, minHeight: minHitArea, padding: `0 ${spacing.md}px`, background: 'none', border: 'none', cursor: 'pointer', textAlign: 'left',
                ...textStyles.label, fontFamily: 'inherit', letterSpacing: 0.4, textTransform: 'uppercase', color: holdsCurrent ? colors.primaryInk : colors.textMuted }}
            >
              <span>{g.label}</span>
              <span aria-hidden style={{ ...textStyles.body, display: 'inline-block', transform: open ? 'rotate(90deg)' : 'none' }}>›</span>
            </button>
            {open ? (
              <div id={listId} style={{ display: 'flex', flexDirection: 'column' }}>
                {g.items.map((n) => (
                  <Link
                    key={n.href} href={n.href} aria-current={n.href === current ? 'page' : undefined}
                    style={{ padding: `${spacing.sm}px ${spacing.md}px ${spacing.sm}px ${spacing.lg}px`, borderRadius: radius.md, background: n.href === current ? colors.primarySoft : 'transparent',
                      ...(n.href === current ? textStyles.label : textStyles.caption), textDecoration: 'none', color: n.href === current ? colors.primaryInk : colors.textMuted }}
                  >{n.label}</Link>
                ))}
              </div>
            ) : null}
          </div>
        );
      })}
    </>
  );
};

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
        <strong style={{ ...textStyles.h2, color: colors.primaryInk }}>Lelelolo</strong>
        <span style={{ ...textStyles.caption, marginBottom: spacing.md }}>Beta · {role === 'master' ? 'Master admin' : 'Franchise'}</span>
        <NavMenu role={role} />
        <div style={{ marginTop: spacing.lg }}><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></div>
      </nav>
      <main style={{ flex: 1, minWidth: 280, padding: spacing.xl, display: 'flex', flexDirection: 'column', gap: spacing.lg }}>
        <H1>{title}</H1>
        {children}
      </main>
    </div>
  );
};
