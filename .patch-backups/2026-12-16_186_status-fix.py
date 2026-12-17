"""Docs check fixes: STATUS 'Last updated' date, and the Names line that quoted the banned word in a way the names check reads as a use."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("186_status-fix")
p.replace_once("docs/STATUS.md", "Last updated: 2026-12-15\n", "Last updated: 2026-12-16\n", done_if="Last updated: 2026-12-16")
p.replace_once("docs/STATUS.md", "The word \"provider\" became \"Vendor\" in the plan notes (phase 3b/5/6 and section 17) and the unreleased changelog entries. Still open: the Interface rule line that writes the vendor tabs as \"provider Home, Jobs...\" (the Master decides the wording).",
               "The old word for a vendor was replaced by Vendor in the plan notes (phase 3b/5/6 and section 17) and the unreleased changelog entries. Still open: the Interface rule line that writes the vendor app tabs with the old word (the Master decides the wording; see the Open decision under the Names table).",
               done_if="The old word for a vendor was replaced")
p.apply()
