"""Phase 31 / part 4c: three tests expected the old English wording "Provider". The texts they check were renamed to Vendor by patch 162
(MASTER_PLAN section 3), so the expectations follow."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("164_rename-test-words")
p.replace_once("packages/types/src/billing.test.ts", "toMatch(/approving new providers/i);", "toMatch(/approving new vendors/i);", done_if="toMatch(/approving new vendors/i)")
p.replace_once("packages/types/src/request.test.ts", "toBe('Provider chosen');", "toBe('Vendor chosen');", done_if="toBe('Vendor chosen')")
p.replace_once("packages/types/src/tracking.test.ts", "expect(v.shopName).toBe('Provider');", "expect(v.shopName).toBe('Vendor');", done_if="expect(v.shopName).toBe('Vendor')")
p.apply()
