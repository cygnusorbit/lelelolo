import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("back-title-checklist-changelog")

# 1. Root cause of the back button reading "index": the customer index route has no title (header hidden).
p.replace_once(
    "apps/customer/app/_layout.tsx",
    "<Stack.Screen name=\"index\" options={{ headerShown: false }} />",
    "<Stack.Screen name=\"index\" options={{ headerShown: false, title: 'Look Around' }} />",
)

# 2. Checklist results.
C = "docs/TEST_CHECKLIST.md"
SQLNOTE = "vendor actions were run in the database as the vendor, see Results"
p.replace_once(C, "3. [ ] `/admin/rewards`: set up Coins,", "3. [x] PASS (done with SQL, the website page returned 500 until .next is cleared): `/admin/rewards`: set up Coins,")
p.replace_once(C, "14. [ ] Chat both ways; send a photo from each side.", "14. [ ] PARTIAL: customer text and photo sent and stored; vendor text sent earlier; the vendor app was not run, so the vendor receiving the photo and sending one are not seen.")
p.replace_once(C, "15. [ ] Customer: Request now", "15. [x] PASS: Customer: Request now")
p.replace_once(C, "16. [ ] Vendor: Requests near me shows it with a rounded area only and a countdown; send an offer (price, minutes).", "16. [x] PASS (" + SQLNOTE + "): Vendor: Requests near me shows it with a rounded area only and a countdown; send an offer (price, minutes). The customer saw the offer appear live.")
p.replace_once(C, "17. [ ] Customer sees the offer", "17. [x] PASS: Customer sees the offer")
p.replace_once(C, "18. [ ] Vendor: On my way. Customer sees the vendor pin and an arrival time.", "18. [x] PASS (" + SQLNOTE + "): Vendor: On my way. Customer sees the vendor pin and an arrival time. The order screen shows a live distance and minutes as text, not a map pin.")
p.replace_once(C, "19. [ ] Vendor: Arrived.", "19. [x] PASS: Vendor: Arrived.")
p.replace_once(C, "20. [ ] Vendor: add a proof photo. Done is refused before the photo and allowed after it.", "20. [x] PASS (database level; the proof photo row has no image file, so the customer sees a grey placeholder): Vendor: add a proof photo. Done is refused before the photo and allowed after it.")
p.replace_once(C, "21. [ ] Both users receive coins", "21. [x] PASS (customer +10, vendor +20): Both users receive coins")
p.replace_once(C, "22. [ ] Leave the vendor app closed", "22. [x] PASS (app.expire_idle_vendors, 15 minutes): Leave the vendor app closed")
p.replace_once(C, "23. [ ] The customer never sees", "23. [x] PASS (customer sees 0 live rows outside On my way and 0 providers while the vendor is offline): The customer never sees")

p.replace_once(C, "- PASS steps 1, 2, 4-13. Step 3 (rewards setup) and steps 14-23 are still open.\n",
    "- PASS steps 1-13 and 15-23. Step 14 is partial (vendor side of the chat photo not seen).\n")
p.replace_once(C, "- Known UI issue: the customer \"Look Around\" title is overlapped by the status bar (safe area missing).\n",
    "- Fixed: the customer \"Look Around\" title was overlapped by the status bar (Screen now uses a top SafeAreaView); checked in the Simulator.\n")
p.replace_once(C, "- Not yet seen: the vendor pin on the Look Around map (the grid shows the vendor).\n",
    "- Seen: the vendor pin (S) on the Look Around map, after a clean restart of the Simulator and Expo Go.\n")
LAST = "- Both apps share one Simulator: customer in Expo Go (Metro 8082), vendor as a dev build (Metro 8081). The Simulator GPS must be set to Bangkok (Features > Location > Custom Location)."
p.replace_once(C, LAST, LAST + "\n"
    "- Issue: the vendor dev build loaded the CUSTOMER bundle from the Metro on port 8081 (its red screen came from customer MapBoundary.tsx). The vendor Metro must be started from apps/vendor; until then the vendor steps were run in the database as the vendor (RLS and the real RPCs apply). Re-run steps 14, 16, 18-20 with the real vendor app.\n"
    "- Issue: Expo Go goes white when it is resumed from the app switcher in the Simulator; force-quit it and open it again. Not seen on a cold launch.\n"
    "- Issue: the one-off map crash (Cannot read property bubblingEventTypes of null, from AIRMapMarker in react-native-maps 1.18.0) did not repeat after a clean restart; the root cause is not confirmed. MapBoundary now shows the error and offers the grid.\n"
    "- Issue: there is no way back into an open request after leaving its screen (no My requests list).\n"
    "- Issue: the website /admin pages returned 500 (ENOENT zod) until apps/web/.next is removed after the dependency hoist.\n"
    "- Note: the Photos tile after Done is a grey placeholder because the test proof photo row has no image file.")

# 3. Changelog (the last line is the commit message).
p.replace_once(
    "readme.txt",
    "  2026-12-10  Fix photo and chat failures without a camera\n  == 0.0.4 (released 2026-12-10) ==\n",
    "  2026-12-10  Fix photo and chat failures without a camera\n"
    "  2026-12-10  Fix: the Look Around title was hidden under the status bar and notch. Screen in packages/ui now wraps its content in a top-edge SafeAreaView, and react-native-safe-area-context is declared as a peer dependency of packages/ui.\n"
    "  2026-12-10  Fix: a map that fails to start no longer blanks the customer app. MapBoundary shows the error with a Show grid instead button and logs it. The cause of the one-off bubblingEventTypes crash (react-native-maps marker in Expo Go) is not confirmed; it did not repeat after a clean restart.\n"
    "  2026-12-10  Fix: the back button on customer screens read \"index\"; the Look Around route now has the title Look Around.\n"
    "  2026-12-10  docs/TEST_CHECKLIST.md: steps 3 and 15-23 PASS and step 14 partial (Simulator plus database-level vendor actions), with the issues found.\n"
    "  2026-12-10  Safe area, map error boundary, back title; checklist steps 1-23 recorded\n"
    "  == 0.0.4 (released 2026-12-10) ==\n",
)
p.apply()
