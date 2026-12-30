"""Patch 297 - readme.txt changelog (Unreleased) and docs/STATUS.md: patches 294-296 and migration 0109.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-29_297_log_patches_294_296.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('297_log_patches_294_296')
p.replace_once('readme.txt',
 "  2026-12-29  Tidy readme changelog, fix duplicate changelog lines\n",
 "  2026-12-29  Fix: the website could never reach the Edge Functions translate-text, translate-messages, translate-app-wording, billing-checkout, billing-refund and billing-set-price (the browser's OPTIONS pre-flight got 405 and there were no CORS headers, so Translate all said \"Could not translate\"); new supabase/functions/_shared/cors.ts, the six functions answer the pre-flight (patch 296). Redeploy the six functions.\n"
 "  2026-12-29  English message texts say Vendor, not provider, in nine messages (migration 0109, written; not yet applied to TEST; tests follow, patch 295). Thai texts and error messages are unchanged.\n"
 "  2026-12-29  supabase/.temp/ is git-ignored and no longer tracked (patch 294).\n"
 "  2026-12-29  Tidy readme changelog, fix duplicate changelog lines\n")
p.replace_once('docs/STATUS.md',
 "- Translation service follow-ups (2026-12-28, patches 286-290)",
 "- Follow-ups 2026-12-29 (patches 294-297): supabase/.temp ignored; English message texts say Vendor (migration 0109, NOT yet applied to TEST); CORS answer added to the six Edge Functions the website calls (found because Translate all failed in the browser; the six must be redeployed, then the key test repeated); migration 0106 still NOT applied to TEST (the confirmation timed out).\n- Translation service follow-ups (2026-12-28, patches 286-290)")
p.apply()
