import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { LanguageToggle, Screen, SettingsPanel, SignOutButton } from '@lelelolo/ui';
import { useSignOut } from '../src/state/PushRegistration';
import { useApis, useAuth } from '../src/state/session';

export default function Settings() {
  const apis = useApis();
  const { status } = useAuth();
  const signOut = useSignOut();
  const actions = useMemo(() => (apis ? asPlatformActions(apis.platform) : null), [apis]);
  return (
    <Screen scroll>
      <LanguageToggle />
      {actions && status === 'signed_in' ? <SettingsPanel actions={actions} screen="customer-settings" /> : null}
      {status === 'signed_in' ? <SignOutButton onSignOut={signOut} /> : null}
    </Screen>
  );
}
