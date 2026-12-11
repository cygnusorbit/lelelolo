"""Docs and changelog for the sign-out button. The last Unreleased line is the commit message (it now covers Phase 7 and the sign-out button).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_49_sign-out-docs.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("sign-out-docs")
p.replace_once("readme.txt", "  2026-12-11  Phase 7: Thai and English in both apps\n",
"  2026-12-11  Sign-out button in both apps (customer My orders, vendor Shop profile; asks first). It removes this phone's push token before signing out, never waits more than 5 seconds for that, and the vendor shop goes offline first. 7 new tests.\n"
"  2026-12-11  Phase 7: Thai and English in both apps, and a sign-out button that removes the push token\n")
p.replace_once("docs/STATUS.md", "- Open: Thai wording review (see Phase 7); no unregister on sign-out.", "- Open: Thai wording review (see Phase 7).\n- Done after Phase 6: sign-out button (customer My orders, vendor Shop profile) that removes this phone's push token first (`signOutWithPush` in packages/supabase/src/pushHook.ts). The vendor shop is set offline before signing out. Unit-tested; not yet tried on a phone. The vendor's saved shop draft stays on the phone after sign-out (the next sign-in replaces it from the server).")
p.replace_once("docs/RELEASE_RUNBOOK.md", "- Not built yet: no unregister on sign-out (the app has no sign-out button yet).", "- Sign-out: the Sign out button (customer My orders, vendor Shop profile) removes this phone's token before signing out. To check on a phone: sign out, then queue a notification for that account; nothing should arrive.")
p.apply()
