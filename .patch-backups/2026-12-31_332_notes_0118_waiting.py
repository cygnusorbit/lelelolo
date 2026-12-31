"""Patch 332, notes only: migration 0118 is NOT on TEST yet (Supabase waits for the user's confirmation) and the dummy shops' hours are not corrected yet."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch('332_notes_0118_waiting')
p.replace_once('readme.txt', "(patch 331, migration 0118, applied to TEST)", "(patch 331, migration 0118, NOT yet applied to TEST: until then no offers, Service badges or Sponsored labels show)")
p.replace_once('docs/STATUS.md', "(2026-12-31, patch 331, migration 0118 applied to TEST)", "(2026-12-31, patch 331, migration 0118 NOT yet applied to TEST, waits for the user's confirmation; until then no offers, Service badges or Sponsored labels show)")
p.replace_once('docs/STATUS.md', "(all dummy shops on TEST had that; their hours were corrected)", "(the 12 dummy shops on TEST have that; their hours are not corrected yet)")
p.apply()
