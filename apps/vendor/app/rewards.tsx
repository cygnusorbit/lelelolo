import { useCallback, useMemo } from 'react';
import { asRewardsActions } from '@lelelolo/supabase';
import { RewardsPanel, Screen, VendorInviteCard } from '@lelelolo/ui';
import { useApis, useAuth } from '../src/state/AuthProvider';

export default function Rewards() {
  const apis = useApis();
  const { userId } = useAuth();
  const actions = useMemo(() => (apis ? asRewardsActions(apis.rewards) : null), [apis]);
  const loadCode = useCallback(() => (apis ? apis.rewards.myInviteCode() : Promise.resolve({ ok: false as const, message: '' })), [apis]);
  return (
    <Screen scroll>
      {apis && actions && userId ? (
        <>
          <RewardsPanel actions={actions} />
          <VendorInviteCard loadCode={loadCode} redeem={(code) => apis.rewards.redeemInvite(code)} />
        </>
      ) : null}
    </Screen>
  );
}
