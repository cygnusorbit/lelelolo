import { useMemo } from 'react';
import { asRewardsActions } from '@lelelolo/supabase';
import { RewardsPanel, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Rewards of a driver (reward rules can be aimed at drivers: website, Rewards). */
export default function Rewards() {
  const apis = useApis();
  const { userId } = useAuth();
  const actions = useMemo(() => (apis ? asRewardsActions(apis.rewards) : null), [apis]);
  return <Screen scroll>{actions && userId ? <RewardsPanel actions={actions} /> : null}</Screen>;
}
