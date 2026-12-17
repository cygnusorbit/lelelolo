"""Docs only: records the user's decisions of 2026-12-15 (driver app = option 2, scope = launch-ready Release 1 + driver mode in the vendor app)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("169_driver-decision-docs")
p.replace_once("docs/MASTER_PLAN.md",
    "Nothing driver-specific is built until this is decided.",
    "**Decided 2026-12-15 by the user: option 2.** Driver mode is built inside the vendor app first (team drivers, Release 1.5); a standalone driver app comes later only if needed. Platform drivers (Release 4) stay after launch.",
    done_if="Decided 2026-12-15 by the user: option 2.")
p.replace_once("docs/MASTER_PLAN.md",
    "and section 14 says nothing driver-specific is built until the driver app decision is made. When it is made, the page is named **Drivers**.",
    "and section 14 said nothing driver-specific is built until the driver app decision is made. That decision is made (2026-12-15, option 2), so the page, named **Drivers**, can now be built.",
    done_if="That decision is made (2026-12-15, option 2)")
p.replace_once("docs/STATUS.md", "Last updated: 2026-12-13\n", "Last updated: 2026-12-15\n", done_if="Last updated: 2026-12-15")
p.replace_once("docs/STATUS.md",
    "Recommendation: option 2 (driver mode in vendor app first, standalone later). Nothing driver-specific is built yet.",
    "Recommendation: option 2 (driver mode in vendor app first, standalone later). DECIDED 2026-12-15 by the user: option 2. Nothing driver-specific is built yet; it may now be built, inside the vendor app.",
    done_if="DECIDED 2026-12-15 by the user: option 2.")
p.replace_once("docs/STATUS.md", "- Phase 32 (2026-12-13): the Master switches each payment method",
    "- Agreed scope (2026-12-15, user): the next stretch is launch-ready Release 1 plus driver mode inside the vendor app (team drivers and a Master Drivers page). Platform drivers (Release 4) and in-app payments (Release 2) come after launch; first launch is cash only.\n"
    "- Phase 32 (2026-12-13): the Master switches each payment method", done_if="- Agreed scope (2026-12-15, user)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
    "  == Unreleased (goes into the next major push) ==\n"
    "  2026-12-15  Decision recorded (docs only): the driver app is option 2, driver mode inside the vendor app first; next stretch is launch-ready Release 1 plus driver mode.\n",
    done_if="Decision recorded (docs only): the driver app")
p.apply()
