"""Patch 333, notes only: migration 0118 is on TEST and the 12 dummy shops have correct opening hours."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch('333_notes_0118_applied')
p.replace_once('readme.txt', "(patch 331, migration 0118, NOT yet applied to TEST: until then no offers, Service badges or Sponsored labels show)", "(patch 331, migration 0118, applied to TEST)")
p.replace_once('docs/STATUS.md', "(2026-12-31, patch 331, migration 0118 NOT yet applied to TEST, waits for the user's confirmation; until then no offers, Service badges or Sponsored labels show)", "(2026-12-31, patch 331, migration 0118 applied to TEST: all four functions match the file and each Country returns its own offers)")
p.replace_once('docs/STATUS.md', "(the 12 dummy shops on TEST have that; their hours are not corrected yet)", "(the 12 dummy shops on TEST had that; corrected to 09:00 to 18:00 every day)")
p.apply()
