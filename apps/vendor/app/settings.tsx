import Constants from 'expo-constants';
import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { analytics } from '../src/state/analytics';
import { AppVersion, LanguageToggle, Screen, SettingsPanel, SignOutButton } from '@lelelolo/ui';
import { useSignOut, useSignOutEverywhere } from '../src/state/PushRegistration';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Settings: language, notifications, privacy, blocked people, account deletion, sign out (this phone or every device) and the app version. */
export default function Settings() {
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const signOutEverywhere = useSignOutEverywhere();
  const actions = useMemo(() => {
    if (!apis) return null;
    const base = asPlatformActions(apis.platform);
    // The analytics choice takes effect on this phone straight away, not only after the server saved it.
    return { ...base, setConsents: async (value: boolean) => { const r = await base.setConsents(value); if (r.ok) analytics.setConsent(value); return r; } };
  }, [apis]);
  const signedIn = status === 'signed_in';
  return (
    <Screen scroll>
      <LanguageToggle />
      {actions && signedIn ? <SettingsPanel actions={actions} /> : null}
      {signedIn ? <SignOutButton onSignOut={signOut} /> : null}
      {signedIn ? <SignOutButton onSignOut={signOutEverywhere} everywhere /> : null}
      <AppVersion version={Constants.expoConfig?.version ?? null} />
    </Screen>
  );
}
