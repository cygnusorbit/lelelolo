"""Correction to patch 192: the plan DOES say what Coins buy (vendor vouchers priced in coins, Release 1.5, MASTER_PLAN line 'The QR redeem engine, with vendor vouchers priced in coins that the vendor scans in store'). The audit wrongly called it a plan gap."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("195_fix-coins-vouchers")
G = "docs/GRAB_AUDIT.md"
p.replace_once(G, "| None; no catalogue to redeem coins exists in the plan. | GAP: needs a plan decision (what can coins buy?). |",
 "| None built. The plan says what coins buy: vendor vouchers priced in coins (Release 1.5: QR redeem engine, the vendor scans the voucher in store). | Not a plan gap. A build gap: the Release 1.5 voucher feature (migration, vendor creates a voucher, customer claims it with coins into a QR wallet, vendor scans) does not exist yet. The Catalogue lists those vouchers. |", done_if="Not a plan gap. A build gap")
p.replace_once(G, "| No way to define what Coins can buy (Catalogue): GAP |", "| No screen yet to create coin-priced vouchers (Vendor creates them; Master and Franchise can fund platform vouchers): build GAP, Release 1.5 |", done_if="build GAP, Release 1.5")
p.replace_once(G, "E8 Rewards tabs (Catalogue needs a plan decision first).", "E8 Rewards tabs (Catalogue lists coin-priced vendor vouchers, so it comes after the Release 1.5 voucher feature: vendor makes a voucher, customer claims it with coins, QR wallet, vendor scans). Correction 2026-12-16: the plan already decides this; my first audit missed it.", done_if="Correction 2026-12-16: the plan already decides this")
S = "docs/STATUS.md"
p.replace_once(S, " Open decision for the Master: what Coins can buy.", " Correction: the plan already says Coins buy vendor vouchers (Release 1.5); the Catalogue waits for that voucher feature, it is not an open decision.", done_if="Correction: the plan already says Coins buy vendor vouchers")
p.apply()
