"""Patch 274: the text scale follows the Grab screenshots (12 / 15 / 17 / 20 / 26, measured from 36 screenshots, see docs/GRAB_STYLE_AUDIT.md).
Root cause: the old scale (12/14/16/18/24) sat about one step below what Grab shows. Every screen reads its size from packages/tokens, so one change there moves the Customer app, the Vendor app and the website together.
Sweep: no raw font sizes exist in apps or packages/ui (checked before the patch); only comments and docs that quote the old numbers are changed here.
Not changed: colours, weights, radius, spacing, the font family."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("274_grab_text_scale")
T = "packages/tokens/src/index.ts"
p.replace_once(T, """/** The five text sizes, measured from the Grab app (24 page title, 18 section title, 16 list title and row, 14 body, 12 caption). */
const BASE_FONT_SIZES = { caption: 12, body: 14, large: 16, title: 18, headline: 24 } as const;
/** Line height in px for each size at 100 percent (Grab: 12/16, 14/18, 16/20, 18/24, 24/30). */
const BASE_LINE_HEIGHTS: Readonly<Record<keyof typeof BASE_FONT_SIZES, number>> = { caption: 16, body: 18, large: 20, title: 24, headline: 30 };""",
"""/** The five text sizes, measured from the Grab screenshots (26 page title, 20 section title, 17 list title and row, 15 body, 12 caption). See docs/GRAB_STYLE_AUDIT.md. */
const BASE_FONT_SIZES = { caption: 12, body: 15, large: 17, title: 20, headline: 26 } as const;
/** Line height in px for each size at 100 percent (12/16, 15/20, 17/22, 20/26, 26/32). */
const BASE_LINE_HEIGHTS: Readonly<Record<keyof typeof BASE_FONT_SIZES, number>> = { caption: 16, body: 20, large: 22, title: 26, headline: 32 };""")
X = "packages/tokens/src/typography.test.ts"
p.replace_once(X, "expect({ ...textStyles.h2 }.fontSize).toBe(Math.round(18 * 1.2));", "expect({ ...textStyles.h2 }.fontSize).toBe(Math.round(20 * 1.2));")
p.replace_once(X, "expect({ ...fontSizes }).toEqual({ caption: 12, body: 14, large: 16, title: 18, headline: 24 });", "expect({ ...fontSizes }).toEqual({ caption: 12, body: 15, large: 17, title: 20, headline: 26 });")
p.replace_once(X, "expect(scaledFontSizes(130)).toEqual({ caption: 16, body: 18, large: 21, title: 23, headline: 31 });", "expect(scaledFontSizes(130)).toEqual({ caption: 16, body: 20, large: 22, title: 26, headline: 34 });")
p.replace_once(X, "expect(fontSizes.body).toBe(14);", "expect(fontSizes.body).toBe(15);")
p.replace_once(X, "expect(s).toMatchObject({ fontSize: 23, fontFamily: 'Prompt_600SemiBold', fontWeight: '400' });", "expect(s).toMatchObject({ fontSize: 26, fontFamily: 'Prompt_600SemiBold', fontWeight: '400' });")
p.replace_once(X, "expect(textStyle('h2').fontSize).toBe(18);", "expect(textStyle('h2').fontSize).toBe(20);")
p.replace_once(X, "it('has eleven roles including the 16 regular menu row'", "it('has eleven roles including the 17 regular menu row'")
p.replace_once(X, "expect(textStyles.row).toMatchObject({ fontSize: 16, fontWeight: '400' });", "expect(textStyles.row).toMatchObject({ fontSize: 17, fontWeight: '400' });")
p.replace_once(X, "expect(textStyles.h3).toMatchObject({ fontSize: 16, fontWeight: '600' });", "expect(textStyles.h3).toMatchObject({ fontSize: 17, fontWeight: '600' });")
p.replace_once(X, "expect(textStyles.bodyMuted.fontSize).toBe(14);", "expect(textStyles.bodyMuted.fontSize).toBe(15);")
p.replace_once(X, "expect(nativeText.body.lineHeight).toBe(18);", "expect(nativeText.body.lineHeight).toBe(20);")
p.replace_once(X, "expect(nativeText.h1.lineHeight).toBe(30);", "expect(nativeText.h1.lineHeight).toBe(32);")
p.replace_once(X, "expect(nativeText.body.lineHeight).toBe(Math.round(18 * 1.3));", "expect(nativeText.body.lineHeight).toBe(Math.round(20 * 1.3));")
# comments that quote the old numbers: name the role, so the number cannot go stale again
p.replace_once("packages/ui/src/Typography.tsx", "/** Card, list item or field title (16 semibold). */", "/** Card, list item or field title (large, semibold). */")
p.replace_once("packages/ui/src/Typography.tsx", "/** Menu row label (16 regular). */", "/** Menu row label (large, regular). */")
p.replace_once("packages/ui/src/HomeViews.tsx", "its name in 14 regular underneath", "its name in body size underneath")
p.replace_once("packages/ui/src/HomeViews.tsx", "a card with a 16 semibold title", "a card with a large semibold title")
# docs
p.replace_once("docs/MASTER_PLAN.md", "screen title 24 bold, section title 18 bold, card or field title and button label 16 semibold, menu row 16 regular, body and secondary body 14 regular, label 12 semibold, caption 12 regular grey, error/success/warning 14.",
 "screen title 26 bold, section title 20 bold, card or field title and button label 17 semibold, menu row 17 regular, body and secondary body 15 regular, label 12 semibold, caption 12 regular grey, error/success/warning 15 (sizes re-measured from 36 Grab screenshots on 2026-12-18, see docs/GRAB_STYLE_AUDIT.md).")
p.replace_once("docs/STATUS.md", "h1 24 bold, h2 18 bold, h3 16 semibold (card title, button label), row 16 regular (menu row, new), body and bodyMuted 14 regular, label 12 semibold, caption 12 regular grey, error/success/warning 14.",
 "h1 26 bold, h2 20 bold, h3 17 semibold (card title, button label), row 17 regular (menu row), body and bodyMuted 15 regular, label 12 semibold, caption 12 regular grey, error/success/warning 15 (raised from 24/18/16/14 on 2026-12-18, patch 274).")
p.replace_once("docs/TEST_CHECKLIST.md", "and the label is 16 semibold.", "and the label is 17 semibold.")
p.replace_once("docs/GRAB_STYLE_AUDIT.md", "## Other styling seen in Grab (approx, pt)", "Patch 274 (2026-12-18) moved our scale to 12 / 15 / 17 / 20 / 26 to match the table above.\n\n## Other styling seen in Grab (approx, pt)")
p.replace_once("readme.txt", "  == 0.0.12 (released 2026-12-17) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-18  Text size like Grab: page title 26, section title 20, card title and menu row 17, body 15, caption 12, measured from 36 Grab screenshots (Customer app, Vendor app and website)\n  2026-12-17  Fix: the Customer app no longer crashes on Home when the phone has no NumberFormat.formatToParts (currency sign now read another way)\n  == 0.0.12 (released 2026-12-17) ==\n")
p.apply()
