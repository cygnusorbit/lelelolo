'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useState, type ReactNode } from 'react';
import { colors, minHitArea, sizes, spacing, textStyles } from '@lelelolo/tokens';
import { canOpen, homeFor, type Area } from '../lib/access';
import { COLLAPSED_KEY, activeHref, groupNav, parseCollapsed } from '../lib/nav';
import { useSession } from '../lib/useSession';
import { useSyncWebTheme } from '../lib/useWebTheme';
import { themeVar } from '../lib/webTheme';
import { Button, Card, H1, Muted, Notice, Stack } from './ui';

/**
 * The page frame (menu, top bar, page header). Sizes and colours come from the theme variables (packages/tokens webThemes.ts), so Grab and
 * Sash share this markup and differ only in values. Under 992 px wide the menu slides in over the page and the top bar always shows.
 * Plain CSS on purpose: media queries and :focus-visible cannot be written in inline styles.
 */
const FRAME_CSS = `
.lx-frame{display:grid;grid-template-columns:var(--lx-menu-width) minmax(0,1fr);grid-template-rows:auto 1fr;min-height:100vh}
.lx-menu{grid-column:1;grid-row:1 / span 2;position:sticky;top:0;height:100vh;overflow-y:auto;box-sizing:border-box;display:flex;flex-direction:column;background:var(--lx-menu);border-right:var(--lx-card-border);box-shadow:var(--lx-card-shadow);z-index:40}
.lx-menu-head{display:flex;flex-direction:column;justify-content:center;gap:2px;min-height:var(--lx-topbar-height);padding:0 ${spacing.lg}px;border-bottom:var(--lx-menu-head-line);box-sizing:border-box}
.lx-menu-body{display:flex;flex-direction:column;gap:${spacing.xs}px;padding:${spacing.md}px ${spacing.sm}px ${spacing.lg}px}
.lx-topbar{grid-column:2;grid-row:1;display:var(--lx-topbar-display);align-items:center;gap:${spacing.md}px;position:sticky;top:0;z-index:20;height:var(--lx-topbar-height);padding:0 var(--lx-content-pad);box-sizing:border-box;background:var(--lx-topbar);border-bottom:1px solid var(--lx-line)}
.lx-main{grid-column:2;grid-row:2;min-width:0;padding:var(--lx-content-pad);display:flex;flex-direction:column;gap:${spacing.lg}px}
.lx-burger{display:none;align-items:center;justify-content:center;width:${minHitArea}px;height:${minHitArea}px;padding:0;background:none;border:none;border-radius:var(--lx-control-radius);color:var(--lx-text);cursor:pointer}
.lx-scrim{display:none}
.lx-brand-mobile{display:none}
.lx-pagehead{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:${spacing.sm}px ${spacing.lg}px}
.lx-crumbs{display:flex;flex-wrap:wrap;list-style:none;margin:0;padding:0}
.lx-crumbs li{color:var(--lx-muted)}
.lx-crumbs li + li::before{content:"/";padding:0 ${spacing.sm}px;opacity:.6}
.lx-crumbs li[aria-current]{color:${colors.primaryInk}}
.lx-crumbs a{color:var(--lx-muted);text-decoration:none}
.lx-crumbs a:hover{text-decoration:underline}
.lx-group-btn{display:flex;align-items:center;justify-content:space-between;gap:${spacing.sm}px;min-height:${minHitArea}px;padding:0 ${spacing.md}px;background:none;border:none;cursor:pointer;text-align:left;font-family:inherit;text-transform:uppercase;letter-spacing:.5px;color:var(--lx-muted)}
.lx-group-btn:focus:not(:focus-visible){outline:none}
.lx-link{display:flex;align-items:center;box-sizing:border-box;min-height:var(--lx-menu-item-height);padding:${spacing.sm}px ${spacing.md}px ${spacing.sm}px ${spacing.lg}px;border-radius:var(--lx-menu-item-radius);text-decoration:none;color:var(--lx-menu-text);background:transparent}
.lx-link:hover{color:${colors.primaryInk}}
.lx-link[aria-current]{background:var(--lx-menu-active-bg);color:${colors.primaryInk}}
@media (max-width:991px){
  .lx-frame{grid-template-columns:minmax(0,1fr)}
  .lx-menu{position:fixed;top:0;left:0;bottom:0;height:auto;width:var(--lx-menu-width);max-width:85vw;transform:translateX(-100%);visibility:hidden;transition:transform 200ms ease,visibility 0s linear 200ms}
  .lx-frame[data-menu="open"] .lx-menu{transform:none;visibility:visible;transition:transform 200ms ease,visibility 0s}
  .lx-frame[data-menu="open"] .lx-scrim{display:block;position:fixed;top:0;right:0;bottom:0;left:0;background:rgba(0,0,0,.4);z-index:30;border:none}
  .lx-topbar{grid-column:1;display:flex;height:calc(var(--lx-topbar-height) + 0px);min-height:${minHitArea + spacing.lg}px;padding:0 ${spacing.md}px}
  .lx-main{grid-column:1;padding:${spacing.lg}px ${spacing.md}px}
  .lx-burger{display:inline-flex}
  .lx-brand-mobile{display:inline}
}
@media (prefers-reduced-motion:reduce){.lx-menu{transition:none!important}}
`;

/** The text style of a menu link without its colour, so the colour comes from the CSS class (Menu links colour, hover, open page). */
const linkFont = (open: boolean) => { const { color: _own, ...font } = open ? textStyles.label : textStyles.caption; return font; };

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
      {groupNav(role).map((g) => {
        const open = !collapsed.includes(g.key);
        const holdsCurrent = g.items.some((i) => i.href === current);
        const listId = `nav-${g.key.replace(/[^a-z0-9]+/gi, '-')}`;
        return (
          <div key={g.key} style={{ display: 'flex', flexDirection: 'column' }}>
            <button
              type="button" className="lx-group-btn" aria-expanded={open} aria-controls={listId} onClick={() => toggle(g.key)}
              style={{ ...textStyles.label, fontFamily: 'inherit', color: holdsCurrent ? colors.primaryInk : themeVar.muted }}
            >
              <span>{g.label}</span>
              <span aria-hidden style={{ ...textStyles.body, display: 'inline-block', transform: open ? 'rotate(90deg)' : 'none' }}>›</span>
            </button>
            {open ? (
              <div id={listId} style={{ display: 'flex', flexDirection: 'column' }}>
                {g.items.map((n) => (
                  <Link key={n.href} href={n.href} className="lx-link" aria-current={n.href === current ? 'page' : undefined} style={linkFont(n.href === current)}>{n.label}</Link>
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
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  useEffect(() => { if (session.status === 'signed_out') router.replace('/login'); }, [session.status, router]);
  // Going to another page closes the menu; Escape closes it too.
  useEffect(() => { setMenuOpen(false); }, [pathname]);
  useEffect(() => {
    if (!menuOpen) return undefined;
    const onKey = (e: globalThis.KeyboardEvent) => { if (e.key === 'Escape') setMenuOpen(false); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [menuOpen]);
  const staffId = session.status === 'signed_in' && session.profile && canOpen(session.profile.role, 'staff') ? session.profile.id : null;
  useSyncWebTheme(staffId);

  if (session.status === 'loading' || session.status === 'signed_out') return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
  if (session.status === 'unconfigured') return <main style={{ padding: spacing.xl, maxWidth: sizes.pageNarrow }}><Card><H1>Not connected yet</H1><Muted>Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local (see apps/web/.env.example), then restart the website.</Muted></Card></main>;

  const role = session.profile?.role ?? null;
  if (!canOpen(role, area)) {
    const home = homeFor(role);
    return (
      <main style={{ padding: spacing.xl, maxWidth: sizes.pageNarrow }}>
        <Card>
          <H1>No access</H1>
          <Notice kind="error">{role === null ? 'Your account has no profile yet.' : 'This account does not have access to this page.'}</Notice>
          <Stack gap={spacing.sm}>
            {home ? <Link href={home}>Go to your page</Link> : <Muted>The website is for franchise staff and the master account. Customers and vendors use the apps.</Muted>}
            <Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} />
          </Stack>
        </Card>
      </main>
    );
  }

  const home = homeFor(role);
  const current = activeHref(pathname);
  const groupLabel = groupNav(role).find((g) => g.items.some((i) => i.href === current))?.label ?? null;
  const roleLabel = role === 'master' ? 'Master admin' : 'Franchise';

  return (
    <div className="lx-frame" data-menu={menuOpen ? 'open' : 'closed'} style={{ color: themeVar.text }}>
      <style>{FRAME_CSS}</style>
      <nav id="lx-menu" className="lx-menu" aria-label="Main">
        <div className="lx-menu-head">
          <strong style={{ ...textStyles.h2, color: colors.primaryInk }}>Lelelolo</strong>
          <span style={{ ...textStyles.caption, color: themeVar.muted }}>Beta · {roleLabel}</span>
        </div>
        <div className="lx-menu-body">
          <NavMenu role={role} />
          <div style={{ marginTop: spacing.lg, padding: `0 ${spacing.md}px` }}><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></div>
        </div>
      </nav>
      <button type="button" className="lx-scrim" aria-label="Close menu" tabIndex={-1} onClick={() => setMenuOpen(false)} />
      <header className="lx-topbar">
        <button type="button" className="lx-burger" aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen} aria-controls="lx-menu" onClick={() => setMenuOpen((o) => !o)}>
          <span aria-hidden style={{ fontSize: textStyles.h1.fontSize, lineHeight: 1 }}>{menuOpen ? '✕' : '☰'}</span>
        </button>
        <strong className="lx-brand-mobile" style={{ ...textStyles.h2, color: colors.primaryInk }}>Lelelolo</strong>
        <span style={{ marginLeft: 'auto', ...textStyles.caption, color: themeVar.muted }}>Beta · {roleLabel}</span>
      </header>
      <main className="lx-main">
        <div className="lx-pagehead">
          <h1 style={{ ...textStyles.h1, fontSize: themeVar.titleSize, fontWeight: themeVar.titleWeight, color: themeVar.text, margin: 0 }}>{title}</h1>
          <nav aria-label="Breadcrumb">
            <ol className="lx-crumbs" style={textStyles.caption}>
              <li>{home ? <Link href={home}>Home</Link> : 'Home'}</li>
              {groupLabel ? <li>{groupLabel}</li> : null}
              <li aria-current="page">{title}</li>
            </ol>
          </nav>
        </div>
        {children}
      </main>
    </div>
  );
};
