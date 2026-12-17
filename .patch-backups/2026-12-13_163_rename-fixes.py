"""Phase 31 / part 4b: two fixes after patch 162. The comment in I18nProvider.tsx talks about a React provider (not the role), so it is put back;
and the menu test expects the renamed franchise group "Vendors"."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("163_rename-fixes")
p.replace_once("packages/i18n/src/I18nProvider.tsx", "Works without a vendor (English)", "Works without a provider (English)", done_if="Works without a provider (English)")
p.replace_once("apps/web/src/lib/nav.test.ts", "'Franchise · Providers'", "'Franchise · Vendors'", done_if="'Franchise · Vendors'")
p.replace_once("apps/web/src/lib/nav.test.ts", "['My franchise', 'Providers', 'Look and brand'", "['My franchise', 'Vendors', 'Look and brand'", done_if="['My franchise', 'Vendors', 'Look and brand'")
p.apply()
