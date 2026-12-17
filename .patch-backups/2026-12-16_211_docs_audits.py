import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("211_docs_audits")
p.replace_once("docs/STATUS.md",
 "- Not done: route map on the order page (orders keep only a rounded, optional location), saved payment cards (Release 2).",
 "- Driver mode and Affiliate audits against MASTER_PLAN (patches 209-210): every plan line has a screen and a database test. The no-self-referral and first-code-wins rules had no test; one was added (affiliates.test.ts). Not built by the plan's own wording: a separate driver app (open decision) and platform drivers (Release 4). Not verified on a phone.\n- Not done: route map on the order page (orders keep only a rounded, optional location), saved payment cards (Release 2).")
p.apply()
