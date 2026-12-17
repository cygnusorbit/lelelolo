"""Patch 244: load the Country settings once (apps and website) so every formatter reads the Country's currency, time zone and distance unit."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("244_country_settings_loading")

# ---- supabase: the call and the loader ----
A = "packages/supabase/src/appearance.ts"
p.replace_once(A, "import { AppearanceRowSchema,", "import { parseCountrySettings, type CountrySettings, AppearanceRowSchema,")
p.replace_once(A, """  /** The text settings (size, weight, font) for this user""", """  /** The currency, time zone, phone code, date format and distance unit of this person's Country (website: Admin, Country settings). */
  async countrySettings(): Promise<ApiResult<CountrySettings>> {
    const { data, error } = await client.rpc('my_country_settings');
    if (error) return failed(error);
    const parsed = parseCountrySettings(data);
    return parsed ? ok(parsed) : unexpected();
  },
  /** The text settings (size, weight, font) for this user""")
p.replace_once(A, """/** For ThemeProvider: the same, for the text settings. */""", """/** For CountrySettingsProvider: waits for the saved sign-in, then asks the server for the person's Country. */
export const countrySettingsLoader = (client: SupabaseClient) => async (): Promise<CountrySettings | null> => {
  await client.auth.getSession();
  const r = await createAppearanceApi(client).countrySettings();
  return r.ok ? r.data : null;
};

/** For ThemeProvider: the same, for the text settings. */""")

# ---- ui: the provider ----
p.create("packages/ui/src/CountrySettingsProvider.tsx", r"""import { Fragment, useEffect, useState, useSyncExternalStore, type ReactNode } from 'react';
import { getCountrySettings, setCountrySettings, subscribeCountrySettings, type CountrySettings } from '@lelelolo/types';

/** How long the app waits for the Country before it shows amounts without a currency sign (offline start). */
export const COUNTRY_SETTINGS_WAIT_MS = 4000;

/**
 * Loads the person's Country settings (currency, time zone, distance unit) and keeps them where every formatter reads them.
 * The screens wait for the first answer (or 4 seconds) so no amount is drawn without its currency. They are drawn again only
 * when the Country really changes, for example after a sign-in in another Country. `reloadKey` asks for a new load (the sign-in state).
 */
export const CountrySettingsProvider = ({ load, reloadKey, children }: { load: () => Promise<CountrySettings | null>; reloadKey: string; children: ReactNode }) => {
  const [ready, setReady] = useState(false);
  const current = useSyncExternalStore(subscribeCountrySettings, getCountrySettings, getCountrySettings);
  useEffect(() => {
    let alive = true;
    const timer = setTimeout(() => { if (alive) setReady(true); }, COUNTRY_SETTINGS_WAIT_MS);
    void load().then((settings) => { if (!alive) return; if (settings) setCountrySettings(settings); setReady(true); }, () => { if (alive) setReady(true); });
    return () => { alive = false; clearTimeout(timer); };
  }, [load, reloadKey]);
  if (!ready) return null;
  const signature = current ? `${current.code}|${current.currency}|${current.timeZone}|${current.distanceUnit}|${current.dateFormat}` : 'none';
  return <Fragment key={signature}>{children}</Fragment>;
};
""")
p.replace_once("packages/ui/src/index.ts", "export * from './AutoTranslate';", "export * from './AutoTranslate';\nexport * from './CountrySettingsProvider';")

# ---- apps ----
GATE = """/** Loads the Country's currency, time zone and distance unit once, and again after a sign-in or sign-out. */
const CountryGate = ({ children }: { children: ReactNode }) => {
  const { status } = useAuth();
  const load = useMemo(() => countrySettingsLoader(client), []);
  return <CountrySettingsProvider load={load} reloadKey={status}>{children}</CountrySettingsProvider>;
};

export default function RootLayout() {"""
C = "apps/customer/app/_layout.tsx"
p.replace_once(C, "import { asRewardsActions, paletteLoader, typographyLoader } from '@lelelolo/supabase';", "import { asRewardsActions, countrySettingsLoader, paletteLoader, typographyLoader } from '@lelelolo/supabase';")
p.replace_once(C, "import { AutoTranslateProvider, RewardPopupHost, ThemeProvider, type TranslateFn } from '@lelelolo/ui';", "import { AutoTranslateProvider, CountrySettingsProvider, RewardPopupHost, ThemeProvider, type TranslateFn } from '@lelelolo/ui';")
p.replace_once(C, "export default function RootLayout() {", GATE)
p.replace_once(C, "        <AuthProvider>\n          <AutoTranslate>", "        <AuthProvider>\n         <CountryGate>\n          <AutoTranslate>")
p.replace_once(C, "          </AutoTranslate>\n        </AuthProvider>", "          </AutoTranslate>\n         </CountryGate>\n        </AuthProvider>")
V = "apps/vendor/app/_layout.tsx"
p.replace_once(V, "import { useEffect, useMemo } from 'react';", "import { useEffect, useMemo, type ReactNode } from 'react';")
p.replace_once(V, "import { asRewardsActions, paletteLoader, typographyLoader } from '@lelelolo/supabase';", "import { asRewardsActions, countrySettingsLoader, paletteLoader, typographyLoader } from '@lelelolo/supabase';")
p.replace_once(V, "import { RewardPopupHost, ThemeProvider } from '@lelelolo/ui';", "import { CountrySettingsProvider, RewardPopupHost, ThemeProvider } from '@lelelolo/ui';")
p.replace_once(V, "export default function RootLayout() {", GATE)
p.replace_once(V, "        <AuthProvider>\n          <VendorProvider>", "        <AuthProvider>\n         <CountryGate>\n          <VendorProvider>")
p.replace_once(V, "          </VendorProvider>\n        </AuthProvider>", "          </VendorProvider>\n         </CountryGate>\n        </AuthProvider>")

# ---- web ----
p.create("apps/web/src/components/CountryGate.tsx", r"""'use client';
import { useEffect, useState, type ReactNode } from 'react';
import { parseCountrySettings, setCountrySettings } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { Muted } from './ui';

/** How long a page waits for the Country before it shows amounts without a currency sign. */
const WAIT_MS = 4000;

/** Loads the person's Country settings (currency, time zone) before any page draws an amount; loads again after a sign-in or sign-out. */
export const CountryGate = ({ children }: { children: ReactNode }) => {
  const [ready, setReady] = useState(false);
  const [signature, setSignature] = useState('none');
  useEffect(() => {
    const client = getClient();
    if (!client) { setReady(true); return undefined; }
    let alive = true;
    const load = async () => {
      const { data, error } = await client.rpc('my_country_settings');
      const settings = error ? null : parseCountrySettings(data);
      if (!alive) return;
      if (settings) { setCountrySettings(settings); setSignature(`${settings.code}|${settings.currency}|${settings.timeZone}`); }
      setReady(true);
    };
    const timer = setTimeout(() => { if (alive) setReady(true); }, WAIT_MS);
    void client.auth.getSession().then(load, () => { if (alive) setReady(true); });
    const { data: sub } = client.auth.onAuthStateChange((event) => { if (event === 'SIGNED_IN' || event === 'SIGNED_OUT') void load(); });
    return () => { alive = false; clearTimeout(timer); sub.subscription.unsubscribe(); };
  }, []);
  if (!ready) return <main style={{ padding: 24 }}><Muted>Loading…</Muted></main>;
  return <div key={signature} style={{ display: 'contents' }}>{children}</div>;
};
""")
L = "apps/web/src/app/layout.tsx"
p.replace_once(L, "import { BetaBanner } from '../components/BetaBanner';", "import { BetaBanner } from '../components/BetaBanner';\nimport { CountryGate } from '../components/CountryGate';")
p.replace_once(L, "<BetaBanner />{children}</body>", "<BetaBanner /><CountryGate>{children}</CountryGate></body>")
p.apply()
