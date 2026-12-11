import { useMemo } from 'react';
import { asRewardsActions } from '@lelelolo/supabase';
import { HandymanInviteCard, RewardsPanel, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../../src/state/session';

export default function Rewards() {
  const apis = useApis();
  const { status } = useAuth();
  const actions = useMemo(() => (apis ? asRewardsActions(apis.rewards) : null), [apis]);
  return (
    <Screen scroll>
      {apis && actions && status === 'signed_in' ? (
        <>
          <RewardsPanel actions={actions} />
          <HandymanInviteCard create={(d) => apis.rewards.inviteHandyman(d)} list={() => apis.rewards.myHandymanInvites()} />
        </>
      ) : null}
    </Screen>
  );
}
