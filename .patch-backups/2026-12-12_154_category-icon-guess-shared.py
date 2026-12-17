"""The automatic icon guess (name -> Ionicons name) moves to packages/types so the website can show the same icon the app will show.
The Categories page now shows the guessed icon (with the word Automatic) instead of only the word."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("154_category-icon-guess-shared")
K = "apps/customer/src/home/categoryIcon.ts"
cur = (ROOT / K).read_text(encoding="utf-8")
if "guessCategoryIconName" in cur:
    rules_start = None
else:
    rules_start = cur.index("const RULES")
    rules_end = cur.index("];", rules_start) + 2
    rules = cur[rules_start:rules_end]
    p.create("packages/types/src/categoryIcon.ts", """// Which icon (an Ionicons name) a category gets when the admin has not chosen one: picked from words in the name.
// The customer app and the website both use this, so the preview on the Categories page is the icon the app draws.
// Unknown categories get the general tools icon. Add a word here when a new category needs its own icon.
""" + rules.replace("const RULES: ReadonlyArray<readonly [RegExp, IconName]>", "const RULES: ReadonlyArray<readonly [RegExp, string]>") + """

export const FALLBACK_CATEGORY_ICON = 'hammer-outline';
export const guessCategoryIconName = (name: string): string => RULES.find(([re]) => re.test(name))?.[1] ?? FALLBACK_CATEGORY_ICON;
""")
    p.create("packages/types/src/categoryIcon.test.ts", """import { describe, expect, it } from 'vitest';
import { FALLBACK_CATEGORY_ICON, guessCategoryIconName } from './categoryIcon';

describe('guessCategoryIconName', () => {
  it('picks an icon from words in the name', () => {
    expect(guessCategoryIconName('Plumbing')).toBe('water-outline');
    expect(guessCategoryIconName('Cleaning')).toBe('sparkles-outline');
    expect(guessCategoryIconName('Electrician')).toBe('flash-outline');
    expect(guessCategoryIconName('Dentist')).toBe('medkit-outline');
  });
  it('falls back to the tools icon for an unknown name', () => {
    expect(guessCategoryIconName('Zzz')).toBe(FALLBACK_CATEGORY_ICON);
  });
});
""")
    p.replace_once("packages/types/src/index.ts", "export * from './seed';\n", "export * from './seed';\nexport * from './categoryIcon';\n", done_if="./categoryIcon")
    new_k = """import { guessCategoryIconName } from '@lelelolo/types';
import { isIconName, type IconName } from '@lelelolo/ui';

// The name-based guess lives in packages/types (the website shows the same preview). Here it only has to be a real icon of the app's icon set.
/** The icon the admin chose (when it is a real icon), otherwise a guess from the name. */
export const categoryIcon = (name: string, chosen?: string | null): IconName => {
  if (chosen && isIconName(chosen)) return chosen;
  const guess = guessCategoryIconName(name);
  return isIconName(guess) ? guess : 'hammer-outline';
};
"""
    p.rewrite(K, new_k, __import__("hashlib").sha1(cur.encode()).hexdigest(), done_if="guessCategoryIconName")

C = "apps/web/src/app/admin/categories/page.tsx"
p.replace_once(C, "import { MAX_DISCLAIMER,", "import { guessCategoryIconName, MAX_DISCLAIMER,", done_if="import { guessCategoryIconName")
p.replace_once(C, "c.icon ? <span key={`c${c.id}`} style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}><IonIcon name={c.icon} size={22} />{c.icon}</span> : 'Automatic',",
 "<span key={`c${c.id}`} style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}><IonIcon name={c.icon ?? guessCategoryIconName(c.name)} size={24} />{c.icon ?? 'Automatic'}</span>,", done_if="guessCategoryIconName(c.name)} size={24}")
p.replace_once(C, "            <Muted>{iconCategory.icon ? `Current icon: ${iconCategory.icon}` : 'Current icon: automatic'}</Muted>\n",
 "            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 12 }}><IonIcon name={iconCategory.icon ?? guessCategoryIconName(iconCategory.name)} size={40} /><Muted>{iconCategory.icon ? `Current icon: ${iconCategory.icon}` : `Automatic: the app shows ${guessCategoryIconName(iconCategory.name)}`}</Muted></span>\n", done_if="Automatic: the app shows")
p.apply()
