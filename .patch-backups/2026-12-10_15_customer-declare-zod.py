import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

# apps/customer imports 'zod' directly (app/order/[vendorId].tsx, src/data/useCatalog.ts) but never
# declared it, so it only resolved by luck of hoisting. Declare it with the same range the shared
# packages (types, supabase, discovery, vendor-core) already use.
p = Patch("customer-declare-zod")
p.replace_once(
    "apps/customer/package.json",
    '    "react-native-url-polyfill": "^2.0.0"\n  },',
    '    "react-native-url-polyfill": "^2.0.0",\n    "zod": "^3.23.8"\n  },',
)
p.apply()
