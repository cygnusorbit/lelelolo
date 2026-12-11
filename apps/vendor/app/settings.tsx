import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { LanguageToggle, Screen, SettingsPanel } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

export default function Settings() {
  const apis = useApis();
  const { status } = useAuth();
  const actions = useMemo(() => (apis ? asPlatformActions(apis.platform) : null), [apis]);
  return (
    <Screen scroll>
      <LanguageToggle />
      {actions && status === 'signed_in' ? <SettingsPanel actions={actions} screen="vendor-settings" /> : null}
    </Screen>
  );
}
