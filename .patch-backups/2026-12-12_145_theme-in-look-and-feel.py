"""Move the Theme link out of its own "My settings" menu group and into Look and feel (Master) / Look and brand (franchise staff).
The page address (/settings/theme) stays. Followed: nav.ts group rules and docs/WEB_ADMIN_STANDARD.md."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("145_theme-in-look-and-feel")
N = "apps/web/src/lib/nav.ts"
p.replace_once(N,
"export type NavItem = { href: string; label: string; area: Area; group: string };",
"/** area 'staff' links (pages every staff member has) are not a group of their own: they join the first of these groups that the person sees: `group` (Master) or `joins` (franchise staff). */\nexport type NavItem = { href: string; label: string; area: Area; group: string; joins?: string };")
p.replace_once(N,
"{ href: '/settings/theme', label: 'Theme', area: 'staff', group: 'My settings' },",
"{ href: '/settings/theme', label: 'Theme', area: 'staff', group: 'Look and feel', joins: 'Look and brand' },")
p.replace_once(N,
"""    const key = `${item.area}:${item.group}`;
    const found = groups.find((g) => g.key === key);""",
"""    const key = `${item.area}:${item.group}`;
    const homes = item.area === 'staff' ? [`master:${item.group}`, `franchise:${item.joins ?? item.group}`] : [key];
    const found = groups.find((g) => homes.includes(g.key));""")
T = "apps/web/src/lib/nav.test.ts"
p.replace_once(T, "'Franchise · Growth', 'Franchise · Safety', 'My settings']);", "'Franchise · Growth', 'Franchise · Safety']);\n    expect(groups.find((g) => g.label === 'Look and feel')?.items.map((i) => i.href)).toContain('/settings/theme');")
p.replace_once(T, "['My franchise', 'Providers', 'Look and brand', 'Growth', 'Safety', 'My settings']);", "['My franchise', 'Providers', 'Look and brand', 'Growth', 'Safety']);\n    expect(groups.find((g) => g.label === 'Look and brand')?.items.map((i) => i.href)).toContain('/settings/theme');")
p.replace_once("docs/STATUS.md", 'My settings > Theme (`/settings/theme`, new menu group "My settings", new access area', 'Look and feel > Theme (`/settings/theme`, menu: joins "Look and feel" for the Master and "Look and brand" for franchise staff; moved there on 2026-12-12; new access area')
p.replace_once("docs/MASTER_PLAN.md", "Where: My settings > Theme on the website", "Where: Look and feel > Theme on the website")
p.replace_once("docs/WEB_ADMIN_STANDARD.md", "theme on **My settings > Theme** and", "theme on **Look and feel > Theme** and")
p.replace_once("docs/WEB_ADMIN_STANDARD.md", "- Page: My settings > Theme (", "- Page: Look and feel > Theme (")
p.replace_once("packages/tokens/src/webThemes.ts", "one on My settings > Theme;", "one on Look and feel > Theme;", done_if="Look and feel > Theme")
p.replace_once("apps/web/src/app/settings/theme/page.tsx", "/** My settings > Theme:", "/** Look and feel > Theme:")
p.replace_once("apps/web/src/lib/access.ts", "for themselves (My settings). */", "for themselves (Theme). */")
p.apply()
