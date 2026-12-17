"""Phase 31 / part 7: docs/STATUS.md records the names work (Names table, names check, Provider to Vendor) and the new Vendors and Customers pages."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

LINE = ("- Phase 31 (2026-12-13): names and missing pages. docs/MASTER_PLAN.md has a Names table (the one source of names) and CLAUDE.md has working rules 19-24 "
        "(names, coverage check, \"Names used\" list). `npm run docs:check` now runs scripts/check_names.py: it fails on the old role word used as the role name and on a named page with no menu link. "
        "The old role word became Vendor in the website, both apps' English text and comments, and these docs (patch 162; Thai text, tests and migrations not touched). "
        "New Master pages Vendors (search, filters, details, Approve and Reject) and Customers (read-only list). No database change. "
        "Not built: a Drivers page (no driver data; waits for the driver app decision, MASTER_PLAN section 14). Open: the Thai word for Vendor, the bottom-tab wording in the Interface rule, "
        "suspend or move a vendor to another franchise and a fee plan per vendor (not in the plan). Unreleased.\n")
p = Patch("167_status-phase31")
p.replace_once("docs/STATUS.md", "Last updated: 2026-12-12\n", "Last updated: 2026-12-13\n", done_if="Last updated: 2026-12-13")
p.replace_once("docs/STATUS.md", "- Phase 30 (2026-12-12): category groups and order.", LINE + "- Phase 30 (2026-12-12): category groups and order.", done_if="- Phase 31 (2026-12-13): names and missing pages.")
p.apply()
