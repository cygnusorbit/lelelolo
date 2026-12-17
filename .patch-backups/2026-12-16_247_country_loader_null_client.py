"""Patch 247: no Supabase client (not configured) means no Country to load; the apps then draw at once, like the theme does (follows paletteLoader in _layout.tsx)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("247_country_loader_null_client")
U = "packages/ui/src/CountrySettingsProvider.tsx"
p.replace_once(U, "load: () => Promise<CountrySettings | null>; reloadKey", "load: (() => Promise<CountrySettings | null>) | null; reloadKey")
p.replace_once(U, "    let alive = true;\n    const timer", "    if (!load) { setReady(true); return undefined; }\n    let alive = true;\n    const timer")
for f, anchor in (("apps/customer/app/_layout.tsx", "const loadTypography = client ? typographyLoader(client) : null;"), ("apps/vendor/app/_layout.tsx", "const loadTypography = client ? typographyLoader(client) : null;")):
    p.replace_once(f, anchor, anchor + "\nconst loadCountry = client ? countrySettingsLoader(client) : null;")
    p.replace_once(f, "  const load = useMemo(() => countrySettingsLoader(client), []);\n  return <CountrySettingsProvider load={load} reloadKey={status}>", "  return <CountrySettingsProvider load={loadCountry} reloadKey={status}>")
p.apply()
