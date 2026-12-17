"""Docs for the notice sender (patch 200, migration 0057)."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

R = Path(os.environ['LELELOLO_ROOT'])
p = Patch("201_docs-notices")
MP = "docs/MASTER_PLAN.md"
p.replace_once(MP, "Not built: a screen for the Master or Franchise to send a notice to all customers, and a delete (bin) on a notice.", "Notices are sent from the website (Master: Notices, Franchise: Franchise notices; at most 3 a day for each audience, in English and Thai), reach each customer as a notification, and a customer can delete one with Delete (migration 0057).", done_if="Franchise notices; at most 3")
src = (R / MP).read_text(encoding="utf-8")
line = next(l for l in src.splitlines() if l.startswith("| **Latest updates**, **Offers**, **New chat** |"))
p.replace_once(MP, line, line + "\n| **Notices**, **Franchise notices** | Website: the page where the Master (to every customer or one franchise) or Franchise staff (their own customers) send a message that appears in Messages, Latest updates | Planned \"Notification centre\"; named 2026-12-16 after the user's \"Next\" (the website menu words follow the existing Promos and Franchise promos pages); built in the notice sender |", done_if="| **Notices**, **Franchise notices**")
ST = "docs/STATUS.md"
p.replace_once(ST, "- Not done: a screen for the Master or Franchise to send notices (Latest updates only shows existing notifications), delete on a notice, camera scan for redeem,", "- Added after \"Next\" (patches 200-201, migration 0057, applied to TEST): website pages Notices (Master) and Franchise notices to send a notice, and Delete on a notification in the app; 4 database tests pass. Not verified on the website in a browser or on a phone.\n- Not done: camera scan for redeem,", done_if="Added after \"Next\"")
TC = "docs/TEST_CHECKLIST.md"
tc = (R / TC).read_text(encoding="utf-8")
last = next(l for l in tc.splitlines() if l.startswith("60. [ ]"))
p.replace_once(TC, last, last + """
61. [ ] Website, Master, Notices: choose Every customer, write both titles, Send notice. The sent list shows it with the number of customers reached.
62. [ ] That customer's app: Messages, Latest updates shows the notice (and a phone notification if promotions are allowed); Delete removes it.
63. [ ] Website, Franchise notices (as franchise staff): the notice reaches only that franchise's customers. A fourth notice in one day is refused.""", done_if="61. [ ] Website, Master, Notices")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n", "  == Unreleased (goes into the next major push) ==\n  2026-12-16  Notices (migration 0057): the Master and Franchise staff can send a notice from the website (Notices, Franchise notices); customers see it in Messages, Latest updates and can delete it\n", done_if="Notices (migration 0057)")
p.apply()
