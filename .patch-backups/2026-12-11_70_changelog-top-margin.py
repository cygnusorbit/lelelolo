import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch
p = Patch("2026-12-11_70_changelog-top-margin")
MSG = "Fix top margin: no double gap under headers, safe area in the filters panel"
p.replace_once("readme.txt", "CHANGELOG\n  == 0.0.9 (released 2026-12-11) ==\n",
"CHANGELOG\n  == Unreleased (goes into the next major push) ==\n  2026-12-11  Fix: the shared Screen added a status-bar gap even under a navigation header, so pages such as Sign in had a double top margin. Screen now clears the status bar only when told (safeTop, used by Look Around, which has no header). The Look Around filters panel is a Modal and had no safe area at all (its first label sat under the clock); it now has its own safe-area provider.\n  2026-12-11  " + MSG + "\n  == 0.0.9 (released 2026-12-11) ==\n")
p.apply()
