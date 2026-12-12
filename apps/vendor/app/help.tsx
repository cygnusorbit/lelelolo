import { useCallback, useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { HelpCentre, Screen } from '@lelelolo/ui';
import { useApis } from '../src/state/AuthProvider';

/** Help Centre: questions and answers, how to reach the team, and the message form. */
export default function Help() {
  const apis = useApis();
  const actions = useMemo(() => (apis ? asPlatformActions(apis.platform) : null), [apis]);
  const loadSettings = useCallback(async () => (apis ? apis.account.settings() : { ok: false as const, message: '' }), [apis]);
  const loadBrand = useCallback(async () => (apis ? apis.account.brand() : { ok: false as const, message: '' }), [apis]);
  return <Screen scroll>{actions ? <HelpCentre actions={actions} loadBrand={loadBrand} screen="vendor-help" loadSettings={loadSettings} /> : null}</Screen>;
}
