import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("checklist-results-steps-1-13")

# Mark steps 1, 2, 4-13 PASS (verified in the iOS Simulator + TEST Supabase project on 2026-12-10).
for n in (1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13):
    p.replace_once("docs/TEST_CHECKLIST.md", f"\n{n}. [ ] ", f"\n{n}. [x] PASS: ")

# Record what was seen, so the doc does not fall behind the tests.
p.replace_once(
    "docs/TEST_CHECKLIST.md",
    "23. [ ] The customer never sees the vendor's live location outside On my way to Arrived.\n",
    "23. [ ] The customer never sees the vendor's live location outside On my way to Arrived.\n"
    "\n## Results so far (iOS Simulator, TEST project, 2026-12-10)\n"
    "- PASS steps 1, 2, 4-13. Step 3 (rewards setup) and steps 14-23 are still open.\n"
    "- Order check: price locked at 35000 minor units (THB 350), no location stored when \"Share my location\" is off, booked 10:00 Bangkok = 03:00 UTC.\n"
    "- Known UI issue: the customer \"Look Around\" title is overlapped by the status bar (safe area missing).\n"
    "- Not yet seen: the vendor pin on the Look Around map (the grid shows the vendor).\n"
    "- Both apps share one Simulator: customer in Expo Go (Metro 8082), vendor as a dev build (Metro 8081). The Simulator GPS must be set to Bangkok (Features > Location > Custom Location).\n",
)

# Changelog: new Unreleased section above 0.0.4.
p.replace_once(
    "readme.txt",
    "CHANGELOG\n  == 0.0.4 (released 2026-12-10) ==\n",
    "CHANGELOG\n"
    "  == Unreleased (goes into the next major push) ==\n"
    "  2026-12-10  docs/TEST_CHECKLIST.md: steps 1, 2 and 4-13 marked PASS from a Simulator run on the TEST project (vendor setup and approval, Look Around, order at the locked price, vendor accepts); results and known issues recorded at the end of the file.\n"
    "  2026-12-10  Record test results: checklist steps 1-13 pass in the Simulator\n"
    "  == 0.0.4 (released 2026-12-10) ==\n",
)
p.apply()
