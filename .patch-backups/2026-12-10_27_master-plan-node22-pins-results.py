import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("master-plan-node22-pins-results")
D = "docs/MASTER_PLAN.md"

p.replace_once(D,
    "open decisions and build status added)",
    "open decisions and build status added; development environment, dependency pins and test results added)")

# New subsection at the end of section 5 (Tech stack), before section 6.
ANCHOR = "\n## 6. Core concepts (data model)\n"
NEW = (
"\n### Development environment and dependency pins (decided 2026-12-10)\n"
"- **Node 22 LTS** on the Mac: `export PATH=\"$(brew --prefix node@22)/bin:$PATH\"`. Node 26 breaks Expo and `pod install`. npm 10.9.9 (the `packageManager` field).\n"
"- **Expo SDK 52** with React Native 0.76.5 and React 18.3.1 in both apps. `react-native-maps` 1.18.0 (the version bundled in Expo Go for SDK 52) is used by the customer app only.\n"
"- **Root `package.json`** hoists `expo-router ~4.0.0` and pins these with npm `overrides`: react-native-reanimated ~3.16.1, react-native-screens ~4.4.0, react-native-safe-area-context 4.12.0, @react-navigation/core 7.13.6, native 7.1.25, routers 7.5.2, elements 2.9.2, native-stack 7.8.6 and bottom-tabs 7.8.12. Without the pins npm installs newer peers that need a newer React Native (errors seen: EXPO_ROUTER_APP_ROOT, Reanimated ERESOLVE, missing query-string, Unknown prop type in react-native-screens).\n"
"- **Declared in each app at SDK 52 versions:** react-native-screens, react-native-safe-area-context, expo-linking and expo-constants; the customer app also declares zod. `expo-linking` has native code: without it the vendor dev build failed with \"Cannot find native module ExpoLinking\". `packages/ui` lists react-native-safe-area-context as a peer dependency.\n"
"- **Dev servers:** the customer app runs in Expo Go (Metro on port 8082); the vendor app is a native dev build (`expo run:ios`, Metro on 8081, started from `apps/vendor`); the website `apps/web` uses port 3001. `apps/*/ios` and `apps/*/android` are generated and git-ignored.\n"
"- After a dependency change that moves packages (for example hoisting), remove `apps/web/.next` before restarting the website, or Next shows ENOENT errors for the old package path.\n"
"- When a pin or the Node version changes, update this section in the same push.\n"
)
p.replace_once(D, ANCHOR, NEW + ANCHOR)

# Build status: one row and an honest paragraph.
p.replace_once(D,
    "\n\nPhase 4 notes: orders are created only",
    "\n| T | Test pass on the TEST Supabase project and the iOS Simulator (docs/TEST_CHECKLIST.md) | Steps 1-13 and 15-23 pass; step 14 partial |\n\nPhase 4 notes: orders are created only")

OLD_TAIL = "Not yet verified: anything on a real phone, the PostGIS functions, the real SMS provider, and any connection to a live Supabase project. Keys for Supabase (test project), Google Maps and the SMS provider are still needed."
NEW_TAIL = (
"Test pass (2026-12-10, TEST Supabase project, iOS Simulator): the migrations ran on the TEST project, the PostGIS search works, and the customer app completed Look Around, ordering, chat with a photo, Request now, tracking text, Done with proof and coins. The vendor-side steps of Request now, tracking and Done were run in the database as the vendor (row-level security and the real functions apply), because the vendor app could not be pointed at its own Metro server in that session. The Simulator map is Apple Maps, not Google Maps.\n\n"
"Not yet verified: anything on a real iPhone (camera, location accuracy, push notifications), the vendor app's own screens for checklist steps 14, 16 and 18-20, the real SMS provider (test numbers only so far), payments (not built), Google Maps keys, and any production Supabase project. One map crash (bubblingEventTypes, react-native-maps marker in Expo Go) happened once and did not repeat; a MapBoundary now shows the error and offers the grid.")
p.replace_once(D, OLD_TAIL, NEW_TAIL)

# Changelog: keep the last line equal to the commit message.
p.replace_once("readme.txt",
    "  2026-12-10  Safe area, map error boundary, back title; checklist steps 1-23 recorded\n",
    "  2026-12-10  docs/MASTER_PLAN.md (the Project doc design/nearby-services-marketplace-design.md): new section Development environment and dependency pins (Node 22, Expo SDK 52 pins and overrides), test results, and what is still not verified.\n"
    "  2026-12-10  Safe area, map error boundary, back title; docs and checklist updated\n")
p.apply()
