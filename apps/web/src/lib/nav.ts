import { canOpen, type Area, type Role } from './access';

/** area 'staff' links (pages every staff member has) are not a group of their own: they join the first of these groups that the person sees: `group` (Master) or `joins` (franchise staff). */
export type NavItem = { href: string; label: string; area: Area; group: string; joins?: string };
export type NavGroup = { key: string; label: string; items: readonly NavItem[] };

/** Every menu link, in the order it appears. A group is the first word of the menu: its links sit under it, in this order. */
export const NAV: readonly NavItem[] = [
  { href: '/admin', label: 'Overview', area: 'master', group: 'General' },
  { href: '/admin/beta', label: 'Beta', area: 'master', group: 'General' },
  { href: '/admin/franchises', label: 'Franchises and staff', area: 'master', group: 'People and places' },
  { href: '/admin/vendors', label: 'Vendors', area: 'master', group: 'People and places' },
  { href: '/admin/customers', label: 'Customers', area: 'master', group: 'People and places' },
  { href: '/admin/drivers', label: 'Drivers', area: 'master', group: 'People and places' },
  { href: '/admin/territories', label: 'Territories and plans', area: 'master', group: 'People and places' },
  { href: '/admin/categories', label: 'Categories', area: 'master', group: 'Catalogue and pricing' },
  { href: '/admin/fees', label: 'Fee plans', area: 'master', group: 'Catalogue and pricing' },
  { href: '/admin/ranking', label: 'Ranking', area: 'master', group: 'Catalogue and pricing' },
  { href: '/admin/member', label: 'Member tiers', area: 'master', group: 'Catalogue and pricing' },
  { href: '/admin/plans', label: 'Pro and plans', area: 'master', group: 'Catalogue and pricing' },
  { href: '/admin/billing', label: 'Billing report', area: 'master', group: 'Money' },
  { href: '/admin/affiliates', label: 'Affiliates', area: 'master', group: 'Money' },
  { href: '/admin/rewards', label: 'Rewards', area: 'master', group: 'Money' },
  { href: '/admin/appearance', label: 'Appearance', area: 'master', group: 'Look and feel' },
  { href: '/admin/countries', label: 'Country settings', area: 'master', group: 'Look and feel' },
  { href: '/admin/languages', label: 'Languages', area: 'master', group: 'Look and feel' },
  { href: '/admin/app-wording', label: 'App wording', area: 'master', group: 'Look and feel' },
  { href: '/admin/message-templates', label: 'Message templates', area: 'master', group: 'Look and feel' },
  { href: '/admin/translation-service', label: 'Translation service', area: 'master', group: 'Look and feel' },
  { href: '/admin/widgets', label: 'Home widgets', area: 'master', group: 'Look and feel' },
  { href: '/admin/promos', label: 'Promos', area: 'master', group: 'Look and feel' },
  { href: '/admin/notices', label: 'Notices', area: 'master', group: 'Look and feel' },
  { href: '/admin/dispatch', label: 'Request now and reminders', area: 'master', group: 'Orders and safety' },
  { href: '/admin/safety', label: 'Safety and help', area: 'master', group: 'Orders and safety' },
  { href: '/admin/campaigns', label: 'Invitation campaigns', area: 'master', group: 'Growth' },
  { href: '/franchise', label: 'My franchise', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/billing', label: 'Plan and billing', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/rules', label: 'Order rules', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/vendor-rules', label: 'Vendor rules', area: 'franchise', group: 'My franchise' },
  { href: '/franchise/pro', label: 'Vendors and Pro', area: 'franchise', group: 'Vendors' },
  { href: '/franchise/pins', label: 'Pinned vendors', area: 'franchise', group: 'Vendors' },
  { href: '/franchise/verification', label: 'Verification', area: 'franchise', group: 'Vendors' },
  { href: '/franchise/reviews', label: 'Reviews', area: 'franchise', group: 'Vendors' },
  { href: '/franchise/moderation', label: 'Moderation', area: 'franchise', group: 'Vendors' },
  { href: '/franchise/demand', label: 'Most wanted', area: 'franchise', group: 'Vendors' },
  { href: '/franchise/appearance', label: 'Franchise appearance', area: 'franchise', group: 'Look and brand' },
  { href: '/franchise/brand', label: 'Brand and LINE', area: 'franchise', group: 'Look and brand' },
  { href: '/franchise/widgets', label: 'Franchise widgets', area: 'franchise', group: 'Look and brand' },
  { href: '/franchise/promos', label: 'Franchise promos', area: 'franchise', group: 'Look and brand' },
  { href: '/franchise/notices', label: 'Franchise notices', area: 'franchise', group: 'Look and brand' },
  { href: '/franchise/campaigns', label: 'Invitation campaigns', area: 'franchise', group: 'Growth' },
  { href: '/franchise/safety', label: 'Safety (SOS)', area: 'franchise', group: 'Safety' },
  { href: '/settings/theme', label: 'Theme', area: 'staff', group: 'Look and feel', joins: 'Look and brand' },
];

/** The groups this person may see, keeping the order above. The Master also opens the franchise pages, so those groups say "Franchise ·" to stay apart. */
export const groupNav = (role: Role | null, items: readonly NavItem[] = NAV): NavGroup[] => {
  const groups: NavGroup[] = [];
  for (const item of items) {
    if (!canOpen(role, item.area)) continue;
    const key = `${item.area}:${item.group}`;
    const homes = item.area === 'staff' ? [`master:${item.group}`, `franchise:${item.joins ?? item.group}`] : [key];
    const found = groups.find((g) => homes.includes(g.key));
    if (found) { (found.items as NavItem[]).push(item); continue; }
    groups.push({ key, label: role === 'master' && item.area === 'franchise' ? `Franchise · ${item.group}` : item.group, items: [item] });
  }
  return groups;
};

/** The link that matches the page being shown: the longest address that is the page or one of its parents ("/admin" only matches itself and its own sub-pages when nothing longer fits). */
export const activeHref = (pathname: string | null, items: readonly NavItem[] = NAV): string | null => {
  if (!pathname) return null;
  const path = pathname.length > 1 ? pathname.replace(/\/$/, '') : pathname;
  const hits = items.filter((i) => path === i.href || path.startsWith(`${i.href}/`));
  return hits.length === 0 ? null : hits.reduce((a, b) => (b.href.length > a.href.length ? b : a)).href;
};

/** Collapsed groups are remembered in the browser, as a list of group keys. Anything unreadable means "nothing collapsed". */
export const COLLAPSED_KEY = 'lelelolo.nav.collapsed';
export const parseCollapsed = (raw: string | null): string[] => {
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((v): v is string => typeof v === 'string').slice(0, 50) : [];
  } catch { return []; }
};
