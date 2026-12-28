"""Patch 275: Outfit is a sixth font the Master can choose in Appearance > Text (open licence, geometric, close to the Grab heading look).
Same list in five places, so all five change together: packages/tokens (FONT_FAMILIES, label, file name), packages/ui/src/fontFiles.ts (the four font files),
packages/ui/package.json (the font package), apps/web TextEditor (preview font), and the database (migration 0078, written separately).
The db test already loops over FONT_FAMILIES, so it now checks that the database accepts Outfit.
Not changed: no font becomes the default; the Master picks it on the website."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("275_font_outfit")
T = "packages/tokens/src/index.ts"
p.replace_once(T, "export const FONT_FAMILIES = ['system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter'] as const;", "export const FONT_FAMILIES = ['system', 'prompt', 'sarabun', 'noto_sans_thai', 'inter', 'outfit'] as const;")
p.replace_once(T, "noto_sans_thai: 'Noto Sans Thai (Thai and English)', inter: 'Inter (English only)',", "noto_sans_thai: 'Noto Sans Thai (Thai and English)', inter: 'Inter (English only)', outfit: 'Outfit (English only)',")
p.replace_once(T, "noto_sans_thai: 'NotoSansThai', inter: 'Inter' };", "noto_sans_thai: 'NotoSansThai', inter: 'Inter', outfit: 'Outfit' };")
p.replace_once(T, "Inter draws English only (Thai falls back to the phone's font).", "Inter and Outfit draw English only (Thai falls back to the phone's font).")
p.replace_once("packages/tokens/src/typography.test.ts", "    expect(fontFaceName('noto_sans_thai', '700')).toBe('NotoSansThai_700Bold');\n", "    expect(fontFaceName('noto_sans_thai', '700')).toBe('NotoSansThai_700Bold');\n    expect(fontFaceName('outfit', '500')).toBe('Outfit_500Medium');\n")
F = "packages/ui/src/fontFiles.ts"
p.replace_once(F, """    '600': require('@expo-google-fonts/inter/600SemiBold/Inter_600SemiBold.ttf'), '700': require('@expo-google-fonts/inter/700Bold/Inter_700Bold.ttf'),
  },
};""", """    '600': require('@expo-google-fonts/inter/600SemiBold/Inter_600SemiBold.ttf'), '700': require('@expo-google-fonts/inter/700Bold/Inter_700Bold.ttf'),
  },
  outfit: {
    '400': require('@expo-google-fonts/outfit/400Regular/Outfit_400Regular.ttf'), '500': require('@expo-google-fonts/outfit/500Medium/Outfit_500Medium.ttf'),
    '600': require('@expo-google-fonts/outfit/600SemiBold/Outfit_600SemiBold.ttf'), '700': require('@expo-google-fonts/outfit/700Bold/Outfit_700Bold.ttf'),
  },
};""")
p.replace_once("packages/ui/package.json", '    "@expo-google-fonts/noto-sans-thai": "^0.4.2",\n', '    "@expo-google-fonts/noto-sans-thai": "^0.4.2",\n    "@expo-google-fonts/outfit": "^0.4.3",\n')
p.replace_once("apps/web/src/components/TextEditor.tsx", "inter: 'Inter, sans-serif' };", "inter: 'Inter, sans-serif', outfit: 'Outfit, sans-serif' };")
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0077_road_route.sql'));\n", "  await db.exec(migration('0077_road_route.sql'));\n  await db.exec(migration('0078_font_outfit.sql'));\n")
p.replace_once("docs/TEST_CHECKLIST.md", "Try Inter: English uses Inter and Thai still shows (phone font), the page says so.", "Try Inter and Outfit: English uses that font and Thai still shows (phone font), the page says so.")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-18  Outfit font: the Master can choose Outfit (English letters, open licence) in Appearance > Text, next to Prompt, Sarabun, Noto Sans Thai and Inter\n")
p.apply()
