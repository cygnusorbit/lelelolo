import Constants from 'expo-constants';
import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { AppVersion, LanguageToggle, Screen, SettingsPanel, SignOutButton } from '@lelelolo/ui';
import { useSignOut, useSignOutEverywhere } from '../src/state/PushRegistration';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Settings: language, notifications, privacy, blocked people, account deletion, sign out (this phone or every device) and the app version. */
export default function Settings() {
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const signOutEverywhere = useSignOutEverywhere();
  const actions = useMemo(() => (apis ? asPlatformActions(apis.platform) : null), [apis]);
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
