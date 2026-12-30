import Constants from 'expo-constants';
import { useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { AppVersion, Button, MenuGroup, MenuRow, Screen, SignOutButton, confirmAction, useLoaded } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';
import { useSignOut } from '../src/state/PushRegistration';

/** Settings of the tablet: language, Leave shop (Shop staff only; the vendor owns the shop), sign out and the app version. */
export default function Settings() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const signedIn = status === 'signed_in';
  const { data: board, error: loadError } = useLoaded(useMemo(() => (apis && signedIn ? apis.store.board : null), [apis, signedIn]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Go back to the home screen under this one (it opens sign-in), so no second copy of it is stacked and no back arrow is left there.
  useEffect(() => { if (status === 'signed_out') router.dismissTo('/'); }, [status, router]);
  const leave = async () => {
    if (!apis || !board || !(await confirmAction(t('store.leaveTitle'), t('store.leaveBody', { shop: board.shopName }), t('store.leave')))) return;
    setBusy(true); setError(null);
    const r = await apis.store.leave();
    setBusy(false);
    if (r.ok) router.dismissTo('/'); else setError(r.message);
  };
  return (
    <Screen scroll>
      <MenuGroup><MenuRow icon="language-outline" label={t('plat.language')} onPress={() => router.push('/language')} /></MenuGroup>
      {board && !board.isVendor ? <Button label={t('store.leave')} variant="secondary" disabled={busy} onPress={() => { void leave(); }} /> : null}
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
      {error ?? loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error ?? loadError}</Text> : null}
      <AppVersion version={Constants.expoConfig?.version ?? null} />
    </Screen>
  );
}
