"""Website menu: group the links by job, with a collapsible header per group.
- apps/web/src/components/Shell.tsx: NAV becomes NAV_GROUPS; new NavMenu (group headers are buttons with aria-expanded,
  the group of the open page starts open, open groups are remembered in localStorage), current page highlighted.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-12_117_web_nav_groups.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch as P, ROOT

p = P('2026-12-12_117_web_nav_groups')
F = 'apps/web/src/components/Shell.tsx'

# 1. Imports
p.replace_once(F,
    "import { useRouter } from 'next/navigation';\nimport { useEffect, type ReactNode } from 'react';\nimport { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';\nimport { canOpen, homeFor, type Area } from '../lib/access';",
    "import { usePathname, useRouter } from 'next/navigation';\nimport { useEffect, useState, type ReactNode } from 'react';\nimport { colors, fontSizes, fontWeights, radius, sizes, spacing } from '@lelelolo/tokens';\nimport { canOpen, homeFor, type Area, type Role } from '../lib/access';")

# 2. The flat NAV list becomes grouped (block located by its first line; must exist exactly once)
src = (ROOT / F).read_text(encoding='utf-8')
start_marker = "const NAV: readonly { href: string; label: string; area: Area }[] = [\n"
if src.count(start_marker) == 1:
    start = src.index(start_marker)
    end = src.index("\n];\n", start) + len("\n];\n")
    old_nav = src[start:end]
    if old_nav.count("{ href: '") != 30:
        p.abort(f"expected 30 menu links in the old NAV list, found {old_nav.count(chr(123) + ' href: ' + chr(39))}; read Shell.tsx before patching")
    new_nav = r'''type NavItem = { href: string; label: string };
type NavGroup = { id: string; label: string; area: Area; items: readonly NavItem[] };

/** Website menu grouped by job. Every link that existed before is in exactly one group. */
const NAV_GROUPS: readonly NavGroup[] = [
  { id: 'm-overview', label: 'Overview', area: 'master', items: [
    { href: '/admin', label: 'Overview' },
    { href: '/admin/beta', label: 'Beta' },
  ] },
  { id: 'm-network', label: 'Franchises', area: 'master', items: [
    { href: '/admin/franchises', label: 'Franchises and staff' },
    { href: '/admin/territories', label: 'Territories and plans' },
  ] },
  { id: 'm-marketplace', label: 'Marketplace', area: 'master', items: [
    { href: '/admin/categories', label: 'Categories' },
    { href: '/admin/dispatch', label: 'Request now and reminders' },
    { href: '/admin/safety', label: 'Safety and help' },
  ] },
  { id: 'm-money', label: 'Money', area: 'master', items: [
    { href: '/admin/fees', label: 'Fee plans' },
    { href: '/admin/plans', label: 'Pro and plans' },
    { href: '/admin/billing', label: 'Billing report' },
  ] },
  { id: 'm-growth', label: 'Growth', area: 'master', items: [
    { href: '/admin/rewards', label: 'Rewards' },
    { href: '/admin/affiliates', label: 'Affiliates' },
    { href: '/admin/promos', label: 'Promos' },
    { href: '/admin/campaigns', label: 'Invitation campaigns' },
  ] },
  { id: 'm-look', label: 'App look', area: 'master', items: [
    { href: '/admin/appearance', label: 'Appearance' },
    { href: '/admin/widgets', label: 'Home widgets' },
  ] },
  { id: 'f-overview', label: 'My franchise', area: 'franchise', items: [
    { href: '/franchise', label: 'My franchise' },
    { href: '/franchise/demand', label: 'Most wanted' },
    { href: '/franchise/rules', label: 'Order rules' },
  ] },
  { id: 'f-providers', label: 'Providers', area: 'franchise', items: [
    { href: '/franchise/pro', label: 'Providers and Pro' },
    { href: '/franchise/verification', label: 'Verification' },
    { href: '/franchise/reviews', label: 'Reviews' },
    { href: '/franchise/moderation', label: 'Moderation' },
    { href: '/franchise/safety', label: 'Safety (SOS)' },
  ] },
  { id: 'f-growth', label: 'Franchise growth', area: 'franchise', items: [
    { href: '/franchise/campaigns', label: 'Invitation campaigns' },
    { href: '/franchise/promos', label: 'Franchise promos' },
  ] },
  { id: 'f-look', label: 'Franchise look', area: 'franchise', items: [
    { href: '/franchise/appearance', label: 'Franchise appearance' },
    { href: '/franchise/brand', label: 'Brand and LINE' },
    { href: '/franchise/widgets', label: 'Franchise widgets' },
  ] },
  { id: 'f-billing', label: 'Franchise billing', area: 'franchise', items: [
    { href: '/franchise/billing', label: 'Plan and billing' },
  ] },
];

const AREA_LABEL: Readonly<Record<Area, string>> = { master: 'Master', franchise: 'Franchise' };
const NAV_OPEN_KEY = 'lelelolo.web.navOpen';

const readOpenGroups = (): string[] => {
  try {
    const raw = window.localStorage.getItem(NAV_OPEN_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === 'string') : [];
  } catch {
    return []; // Storage blocked or unreadable (private window): the menu still works, it only forgets which groups were open.
  }
};
const saveOpenGroups = (ids: readonly string[]): void => {
  try {
    window.localStorage.setItem(NAV_OPEN_KEY, JSON.stringify(ids));
  } catch {
    // Storage blocked (private window): nothing to keep, the menu still works.
  }
};

const Chevron = ({ open }: { open: boolean }) => (
  <svg aria-hidden="true" width={fontSizes.body} height={fontSizes.body} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={sizes.borderThick} strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0, transform: open ? 'rotate(90deg)' : 'none' }}>
    <path d="M9 6l6 6-6 6" />
  </svg>
);

/** Grouped menu. Each group header is a button that opens and closes its links; the group of the open page is always opened on arrival. */
const NavMenu = ({ role }: { role: Role | null }) => {
  const pathname = usePathname() ?? '';
  const groups = NAV_GROUPS.filter((g) => canOpen(role, g.area));
  const currentGroup = groups.find((g) => g.items.some((i) => i.href === pathname))?.id ?? null;
  const [open, setOpen] = useState<readonly string[]>(currentGroup ? [currentGroup] : []);

  useEffect(() => {
    const saved = readOpenGroups();
    setOpen(currentGroup && !saved.includes(currentGroup) ? [...saved, currentGroup] : saved);
  }, [currentGroup]);

  const toggle = (id: string) => {
    const next = open.includes(id) ? open.filter((x) => x !== id) : [...open, id];
    setOpen(next);
    saveOpenGroups(next);
  };

  const showAreaLabels = new Set(groups.map((g) => g.area)).size > 1;
  return (
    <>
      {groups.map((g, i) => {
        const isOpen = open.includes(g.id);
        const listId = `nav-group-${g.id}`;
        const startsArea = showAreaLabels && (i === 0 || groups[i - 1]?.area !== g.area);
        return (
          <div key={g.id} style={{ display: 'flex', flexDirection: 'column', gap: spacing.xs }}>
            {startsArea ? (
              <span style={{ fontSize: fontSizes.caption, fontWeight: fontWeights.bold, color: colors.textMuted, textTransform: 'uppercase', padding: `0 ${spacing.md}px`, marginTop: i === 0 ? 0 : spacing.md }}>{AREA_LABEL[g.area]}</span>
            ) : null}
            <button type="button" aria-expanded={isOpen} aria-controls={listId} onClick={() => toggle(g.id)} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: spacing.sm, width: '100%', padding: `${spacing.sm}px ${spacing.md}px`, border: 'none', borderRadius: radius.md, background: 'transparent', color: colors.text, font: 'inherit', fontSize: fontSizes.body, fontWeight: fontWeights.semibold, textAlign: 'left', cursor: 'pointer' }}>
              <span>{g.label}</span>
              <Chevron open={isOpen} />
            </button>
            <div id={listId} hidden={!isOpen} style={{ display: isOpen ? 'flex' : 'none', flexDirection: 'column', gap: spacing.xs, paddingLeft: spacing.md }}>
              {g.items.map((n) => {
                const active = n.href === pathname;
                return (
                  <Link key={n.href} href={n.href} aria-current={active ? 'page' : undefined} style={{ padding: `${spacing.sm}px ${spacing.md}px`, borderRadius: radius.md, color: active ? colors.primaryInk : colors.text, background: active ? colors.primarySoft : 'transparent', fontWeight: active ? fontWeights.semibold : fontWeights.regular, textDecoration: 'none', fontSize: fontSizes.body }}>{n.label}</Link>
                );
              })}
            </div>
          </div>
        );
      })}
    </>
  );
};
'''
    # every old link must survive in the new groups
    import re
    old_links = sorted(re.findall(r"\{ href: '([^']+)', label: '([^']+)'", old_nav))
    new_links = sorted(re.findall(r"\{ href: '([^']+)', label: '([^']+)' \}", new_nav))
    if old_links != new_links:
        p.abort(f"menu links differ between old and new lists:\nold only: {set(old_links) - set(new_links)}\nnew only: {set(new_links) - set(old_links)}")
    p.replace_once(F, old_nav, new_nav)
elif "const NAV_GROUPS: readonly NavGroup[] = [" not in src:
    p.abort(f"{F}: the NAV list was not found exactly once ({src.count(start_marker)} times) and NAV_GROUPS is not there either")

# 3. The flat link loop becomes the grouped menu
p.replace_once(F,
    "        {NAV.filter((n) => canOpen(role, n.area)).map((n) => (\n          <Link key={n.href} href={n.href} style={{ padding: `${spacing.sm}px ${spacing.md}px`, borderRadius: radius.md, color: colors.text, textDecoration: 'none', fontSize: fontSizes.body }}>{n.label}</Link>\n        ))}\n",
    "        <NavMenu role={role} />\n")

p.apply()
