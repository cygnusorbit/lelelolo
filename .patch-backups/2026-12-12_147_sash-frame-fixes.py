"""Phase 29F fixes found by the browser check: (1) menu links ignored the Menu links colour (the text style's own colour won), so the colour setting and
the hover colour did nothing; (2) the page title was 24 px, Sash's is 20 px weight 500 (new frame values titleSize / titleWeight; Grab keeps the app's h1)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("147_sash-frame-fixes")
p.superseded_if('packages/tokens/src/webThemes.ts', 'cardHeadPad: string', "148")
S = "apps/web/src/components/Shell.tsx"
p.replace_once(S, "style={n.href === current ? textStyles.label : textStyles.caption}>{n.label}</Link>",
               "style={linkFont(n.href === current)}>{n.label}</Link>")
p.replace_once(S, "/** The menu: links in groups.",
"""/** The text style of a menu link without its colour, so the colour comes from the CSS class (Menu links colour, hover, open page). */
const linkFont = (open: boolean) => { const { color: _own, ...font } = open ? textStyles.label : textStyles.caption; return font; };

/** The menu: links in groups.""")
p.replace_once(S, "          <H1>{title}</H1>\n          <nav aria-label=\"Breadcrumb\">",
               "          <h1 style={{ ...textStyles.h1, fontSize: themeVar.titleSize, fontWeight: themeVar.titleWeight, color: themeVar.text, margin: 0 }}>{title}</h1>\n          <nav aria-label=\"Breadcrumb\">")
T = "packages/tokens/src/webThemes.ts"
p.replace_once(T, "import { derivedColors, type Palette, type PaletteKey, type radius } from './index';",
               "import { derivedColors, textStyles, type Palette, type PaletteKey, type radius } from './index';")
p.replace_once(T, "  readonly contentPad: number;\n};", "  readonly contentPad: number;\n  /** Page title size and weight; null = the app's own h1 style. */\n  readonly titleSize: number | null;\n  readonly titleWeight: number | null;\n};")
p.replace_once(T, "menuActiveFill: true, contentPad: 24 },", "menuActiveFill: true, contentPad: 24, titleSize: null, titleWeight: null },")
p.replace_once(T, "menuActiveFill: false, contentPad: 32 },", "menuActiveFill: false, contentPad: 32, titleSize: 20, titleWeight: 500 },")
p.replace_once(T, "'--lx-menu-head-line', '--lx-content-pad',\n]", "'--lx-menu-head-line', '--lx-content-pad', '--lx-title-size', '--lx-title-weight',\n]")
p.replace_once(T, "    '--lx-content-pad': `${f.contentPad}px`,\n",
               "    '--lx-content-pad': `${f.contentPad}px`,\n    '--lx-title-size': `${f.titleSize ?? textStyles.h1.fontSize}px`,\n    '--lx-title-weight': String(f.titleWeight ?? textStyles.h1.fontWeight),\n")
W = "apps/web/src/lib/webTheme.ts"
p.replace_once(W, "menuHeadLine: v('--lx-menu-head-line'), contentPad: v('--lx-content-pad'),",
               "menuHeadLine: v('--lx-menu-head-line'), contentPad: v('--lx-content-pad'), titleSize: v('--lx-title-size'), titleWeight: v('--lx-title-weight'),")
p.apply()
