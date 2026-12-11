"""Sign-out button that removes this phone's push token first (so the next person on the phone does not get the old notifications).
- packages/supabase/src/pushHook.ts: unregisterForPush, signOutWithPush (unregister while still signed in, never blocks sign-out for more than 5 s, then sign out).
- packages/ui/src/SignOutButton.tsx: shared button with a confirm dialog and an error line (follows LanguageToggle / confirmAction).
- apps/*/src/state/PushRegistration.tsx: useSignOut hook (the app knows how to load its own notification module).
- Customer: button at the bottom of My orders when signed in. Vendor: at the bottom of Shop profile; it also sets the shop offline first.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_46_sign-out-push.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("sign-out-push")
for k, en, th in [
 ("auth.signOut", "Sign out", "ออกจากระบบ"),
 ("auth.signOutAsk", "Sign out?", "ออกจากระบบหรือไม่"),
 ("auth.signOutBody", "This phone will stop getting notifications for this account.", "โทรศัพท์เครื่องนี้จะหยุดได้รับการแจ้งเตือนของบัญชีนี้"),
]:
    p.add(k, en, th)

# ---- shared logic
f = "packages/supabase/src/pushHook.ts"
p.replace_once(f, "import { createPushApi, pickPushLocale, type PushApp, type PushLocale, type PushModule } from './push';",
  "import { createPhoneAuth, type AuthResult } from './auth';\nimport { createPushApi, pickPushLocale, type PushApp, type PushLocale, type PushModule } from './push';")
p.replace_once(f, "/** Call once inside the sign-in provider. Registers after sign-in; does nothing while signed out. */",
"""/** Removes this phone's token from the signed-in account. It never asks for permission: no permission means no token was saved. */
export const unregisterForPush = async (client: SupabaseClient, loadNative: LoadNativePush, warn: (...args: unknown[]) => void = console.warn): Promise<void> => {
  const native = await loadNative();
  if (!native || !native.isPhysicalDevice || !native.projectId) return;
  if ((await native.push.getPermissionsAsync()).status !== 'granted') return;
  const token = (await native.push.getExpoPushTokenAsync({ projectId: native.projectId })).data;
  const result = await createPushApi(client, native.push).unregister(token);
  if (!result.ok) warn('[push]', result.message);
};

export const UNREGISTER_WAIT_MS = 5000;

/**
 * Sign out. The token is removed first, while the person is still signed in (the database only lets the owner remove it).
 * A slow network or a failure there is logged and never keeps someone signed in: sign-out waits at most UNREGISTER_WAIT_MS for it.
 */
export const signOutWithPush = async (client: SupabaseClient, loadNative: LoadNativePush, warn: (...args: unknown[]) => void = console.warn, waitMs: number = UNREGISTER_WAIT_MS): Promise<AuthResult> => {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const limit = new Promise<void>((resolve) => { timer = setTimeout(resolve, waitMs); });
  try {
    await Promise.race([unregisterForPush(client, loadNative, warn), limit]);
  } catch (error) {
    warn('[push] could not remove this phone before sign-out', error);
  } finally {
    clearTimeout(timer);
  }
  return createPhoneAuth(client.auth).signOut();
};

/** Call once inside the sign-in provider. Registers after sign-in; does nothing while signed out. */""")

# ---- shared button
p.create("packages/ui/src/SignOutButton.tsx", """import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button } from './Button';
import { confirmAction } from './confirm';

type Result = { ok: true } | { ok: false; message: string };

/** Asks first, then signs out. The app passes the function (it knows how to remove its own push token); a failure shows under the button. */
export const SignOutButton = ({ onSignOut }: { onSignOut: () => Promise<Result> }) => {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const press = async () => {
    if (busy || !(await confirmAction(t('auth.signOutAsk'), t('auth.signOutBody'), t('auth.signOut')))) return;
    setBusy(true); setError(null);
    const r = await onSignOut();
    setBusy(false);
    if (!r.ok) setError(r.message);
  };
  return (
    <View style={{ gap: spacing.sm }}>
      <Button label={busy ? t('common.loading') : t('auth.signOut')} variant="secondary" onPress={() => { void press(); }} disabled={busy} />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{error}</Text> : null}
    </View>
  );
};
""")
p.replace_once("packages/ui/src/index.ts", "export * from './LanguageToggle';\n", "export * from './LanguageToggle';\nexport * from './SignOutButton';\n")

# ---- customer
f = "apps/customer/src/state/PushRegistration.tsx"
p.replace_once(f, "import { usePushRegistration, usePushTap, type NativePush, type PushTapModule } from '@lelelolo/supabase';",
  "import { signOutWithPush, usePushRegistration, usePushTap, type AuthResult, type NativePush, type PushTapModule } from '@lelelolo/supabase';")
p.replace_once(f, "/** Put once inside the sign-in provider.",
"""/** Sign out of the customer app: this phone's push token is removed first. */
export const useSignOut = (): (() => Promise<AuthResult>) => {
  const { client } = useAuth();
  const { locale } = useLocale();
  const load = useMemo(() => () => loadNativePush(locale), [locale]);
  return useCallback(async () => (client ? signOutWithPush(client, load) : { ok: true }), [client, load]);
};

/** Put once inside the sign-in provider.""")
f = "apps/customer/app/orders/index.tsx"
p.replace_once(f, "import { Button, LanguageToggle, OrderListItem, Screen } from '@lelelolo/ui';", "import { Button, LanguageToggle, OrderListItem, Screen, SignOutButton } from '@lelelolo/ui';")
p.replace_once(f, "import { useAuth, useOrders } from '../../src/state/session';", "import { useSignOut } from '../../src/state/PushRegistration';\nimport { useAuth, useOrders } from '../../src/state/session';")
p.replace_once(f, "  const { status } = useAuth();\n", "  const { status } = useAuth();\n  const signOut = useSignOut();\n")
p.replace_once(f, "      <LanguageToggle />\n", "      <LanguageToggle />\n      {status === 'signed_in' ? <SignOutButton onSignOut={signOut} /> : null}\n")

# ---- vendor
f = "apps/vendor/src/state/PushRegistration.tsx"
p.replace_once(f, "import { usePushRegistration, usePushTap, type NativePush, type PushTapModule } from '@lelelolo/supabase';",
  "import { signOutWithPush, usePushRegistration, usePushTap, type AuthResult, type NativePush, type PushTapModule } from '@lelelolo/supabase';")
p.replace_once(f, "/** Put once inside the sign-in provider.",
"""/** Sign out of the vendor app: this phone's push token is removed first. */
export const useSignOut = (): (() => Promise<AuthResult>) => {
  const { client } = useAuth();
  const { locale } = useLocale();
  const load = useMemo(() => () => loadNativePush(locale), [locale]);
  return useCallback(async () => (client ? signOutWithPush(client, load) : { ok: true }), [client, load]);
};

/** Put once inside the sign-in provider.""")
f = "apps/vendor/app/profile.tsx"
p.replace_once(f, "import { Button, LanguageToggle, Screen, TextField } from '@lelelolo/ui';", "import { Button, LanguageToggle, Screen, SignOutButton, TextField } from '@lelelolo/ui';")
p.replace_once(f, "import { useApis, useCategories } from '../src/state/AuthProvider';", "import { useApis, useCategories } from '../src/state/AuthProvider';\nimport { useSignOut } from '../src/state/PushRegistration';")
p.replace_once(f, "  const { state, dispatch } = useVendor();\n", "  const { state, dispatch, sync } = useVendor();\n  const signOut = useSignOut();\n")
# A provider who signs out must not stay visible on the map: go offline first (best effort), then sign out.
p.replace_once(f, "      <LanguageToggle />\n", "      <LanguageToggle />\n      <SignOutButton onSignOut={async () => { await sync.setOnline(false).catch(() => null); return signOut(); }} />\n")
p.finish()
