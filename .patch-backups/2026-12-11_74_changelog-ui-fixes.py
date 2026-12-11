import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch
p = Patch("2026-12-11_74_changelog-ui-fixes")
OLD = "  2026-12-11  Fix top margin: no double gap under headers, safe area in the filters panel\n"
MSG = "Fix top margin and found-in-Simulator UI bugs: completion card, empty notifications, i18n warning"
p.replace_once("readme.txt", OLD,
"""  2026-12-11  Fix (found by running the customer app in the Simulator): the order screen showed a card titled "Completion confirmed" asking for a code and a "Job done" button on an order that was already done and never confirmed. The card is now titled "Confirm the job is done" until confirmed and is hidden on a finished order with nothing left to confirm.
  2026-12-11  Notifications: the empty state is now a proper card with a short explanation instead of one tiny grey line. The translation library no longer logs a warning about plural support on every start (the catalog has no plural messages, so it uses the v3 resolver).
  2026-12-11  """ + MSG + "\n")
p.apply()
