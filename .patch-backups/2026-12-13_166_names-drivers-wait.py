"""Phase 31 / part 6: the Names table lists Vendors and Customers as the pages that exist; the Drivers page waits for the driver decision in
MASTER_PLAN section 14 (nothing driver-specific is built until it is made), so it is named as an open gap instead of being listed as built."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("166_names-drivers-wait")
p.replace_once("docs/MASTER_PLAN.md",
    "**Pages named after the role (added 2026-12-13, on the instruction \"follow the master plan\"):** Vendors, Customers, Drivers.\n",
    "**Pages named after the role (added 2026-12-13, on the instruction \"follow the master plan\"):** Vendors, Customers.\n\n**Gap, not built:** a Drivers page for the Master. There is no driver data yet (no driver or team table), and section 14 says nothing driver-specific is built until the driver app decision is made. When it is made, the page is named **Drivers**.\n",
    done_if="**Gap, not built:** a Drivers page")
p.apply()
