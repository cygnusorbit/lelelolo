"""Phase 7e: docs and changelog for in-app Thai and English.
- readme.txt: a new "Unreleased" block above 0.0.5 (the release script turns it into the next version). The last line equals the commit message.
- docs/STATUS.md: Phase 7 section, Phase 6 "Open" line updated, latest-work line.
- docs/RELEASE_RUNBOOK.md: the Thai review step, the language switch and the export.
Decision recorded here (STATUS.md): i18next core with a small React context, not react-i18next. docs/MASTER_PLAN.md still says only "i18next", which stays true.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_45_i18n-docs-changelog.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("i18n-docs-changelog")

p.replace_once("readme.txt", "CHANGELOG\n  == 0.0.5 (released 2026-12-11) ==\n", "CHANGELOG\n"
"  == Unreleased (goes into the next major push) ==\n"
"  2026-12-11  New package packages/i18n (i18next core plus a small React context): the apps now run in Thai or English. The language starts from the phone's setting, can be switched with a slide toggle (vendor Shop profile, customer My orders) and is saved on the phone. Missing Thai text is a type error.\n"
"  2026-12-11  Shared wording moved to the catalog (397 messages in packages/i18n/src/messages): order, payment and photo labels, server error messages, request and booking text, validation messages, weekday and month names, distance and time-ago formats. Tests keep English as the default.\n"
"  2026-12-11  All customer and vendor screens, the shared UI (order rows and detail, tracking card, chat, phone sign-in, confirm dialog), the Look Around filters, cards and map, and every screen title use the catalog. The admin website stays English only for the beta.\n"
"  2026-12-11  Tests: a coverage test fails when English text is typed into a screen, a Thai test for the shared logic, the catalog parity test; the profile photo upload now reuses MAX_PHOTO_BYTES. npm run i18n:export writes docs/i18n-review.csv for a Thai speaker to check the wording.\n"
"  2026-12-11  Phase 7: Thai and English in both apps\n"
"  == 0.0.5 (released 2026-12-11) ==\n")

p.replace_once("docs/STATUS.md", "- Open: Thai wording review; in-app Thai (i18next); no unregister on sign-out.", "- Open: Thai wording review (see Phase 7); no unregister on sign-out.")
p.replace_once("docs/STATUS.md", "- Latest work (2026-12-10): Phase 3b", "- Latest work (2026-12-11): Phase 7, in-app Thai and English (see its section below). Earlier (2026-12-10): Phase 3b")
p.replace_once("docs/STATUS.md", "\n## Phase 6 (2026-12-11)\n", "\n## Phase 7 (2026-12-11)\n"
"- Built: the customer and vendor apps run in Thai or English. `packages/i18n` holds the catalog (en.ts, th.ts: same keys or a type error), `useT()` for screens and `translate()` for shared code. The phone's language is the default; a slide toggle (vendor Shop profile, customer My orders) switches it and the choice is saved on the phone. The language also goes to the push token, so notifications follow it.\n"
"- Decisions: i18next core with a small React context instead of react-i18next (fewer dependencies, no extra native module); language from `Intl` instead of expo-localization; dates show Thai weekday and month names and no year yet (so the Buddhist-year question is not needed until a year is shown); the admin website stays English only for the beta; category names come from the database and stay as stored (no Thai names yet).\n"
"- Tests: catalog parity and placeholders, a Thai test for the shared logic, and a coverage test that fails when English text is typed into a screen. `npm run i18n:export` writes docs/i18n-review.csv (key, English, Thai) for a native Thai speaker; the Thai wording was written by Claude and has not been reviewed.\n"
"- YOU, after `git pull`: run `npm install` (new package packages/i18n, new dependency i18next; commit the changed package-lock.json), then rebuild nothing native (no native module was added); `bash scripts/dev-customer.sh` and `bash scripts/dev-vendor.sh` as usual.\n"
"- Open: Thai wording review; Thai names for categories (needs a database column); a language setting at first sign-in; web admin in Thai; nothing here has been seen on a phone yet.\n"
"\n## Phase 6 (2026-12-11)\n")

p.replace_once("docs/RELEASE_RUNBOOK.md", "- Notification language:", "- App language: the apps start in the phone's language (Thai or English) and a slide toggle switches it (vendor Shop profile, customer My orders). Before the public beta, send docs/i18n-review.csv (`npm run i18n:export`) to a native Thai speaker and put the fixes in packages/i18n/src/messages/th.ts. The push text for notifications lives in SQL (migration 0011), so check it in the same review.\n- Notification language:")
p.apply()
