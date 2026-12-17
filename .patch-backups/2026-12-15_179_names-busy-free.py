"""Docs only: record the approved words Busy and Free (Team list) in the MASTER_PLAN Names table. Approved by the user 2026-12-15."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("179_names-busy-free")
p.replace_once("docs/MASTER_PLAN.md", "| **Name card**, **Scan** |",
               "| **Busy**, **Free** | Vendor app, Team screen: whether a driver has an open job | Release 1.5 \"Vendor's own drivers and team\" (\"busy/free status and completed jobs\"); approved 2026-12-15 |\n| **Name card**, **Scan** |", done_if="**Busy**, **Free**")
p.replace_once("docs/STATUS.md", "- Phase 39 (2026-12-15):", "- Names (2026-12-15): **Busy**, **Free** approved and added to the Names table.\n- Phase 39 (2026-12-15):", done_if="**Busy**, **Free** approved")
p.apply()
