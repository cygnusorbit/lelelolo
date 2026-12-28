"""Patch 293 - (a) scripts/update_version.py: do not add the commit message as an extra changelog line when the section already has an entry dated today
(this is what produced the duplicate lines at the end of 0.0.13); (b) readme.txt: put back the missing 0.0.11 heading.
(b) is read from the file itself: 0.0.11's own summary line ("Release 0.0.11: ...", dated 2026-12-12) ends the block that starts at Phase 25A (2026-12-12);
everything dated 2026-12-13 or later belongs to 0.0.12. The short commit-message lines of older versions are the push log of minor pushes and stay.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-28_293_changelog_script_and_0011.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('293_changelog_script_and_0011')
p.replace_once('scripts/update_version.py',
 "        if commit_msg not in \" \".join(section):\n",
 "        # A section that already has an entry dated today was written by hand: do not add the commit message as a second line about the same work.\n"
 "        logged_today = any(l.startswith(f\"{today}  \") for l in section)\n"
 "        if commit_msg not in \" \".join(section) and not logged_today:\n")
p.replace_once('readme.txt',
 "  2026-12-12  Phase 25A (migration 0033): Stripe Billing for the Pro plan",
 "  == 0.0.11 (released 2026-12-12) ==\n  2026-12-12  Phase 25A (migration 0033): Stripe Billing for the Pro plan")
p.apply()
