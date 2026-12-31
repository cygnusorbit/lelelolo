import { useRouter } from 'expo-router';
import { useMemo, useState } from 'react';
import { View } from 'react-native';
import { asRewardsActions } from '@lelelolo/supabase';
import { useT } from '@lelelolo/i18n';
import { spacing } from '@lelelolo/tokens';
import { Chip, EmptyState, HandymanInviteCard, RewardsPanel, Screen } from '@lelelolo/ui';
import { VoucherCatalogue } from '../../src/components/VoucherCatalogue';
import { WaysToEarn } from '../../src/components/WaysToEarn';
import { useApis, useAuth } from '../../src/state/session';

type Tab = 'catalogue' | 'ways';

/** Rewards tab (Grab IMG_5791/5792): the coin balance, two toggles Catalogue and Ways to earn, then the picked list. */
export default function Rewards() {
  const t = useT();
  const apis = useApis();
  const router = useRouter();
  const { status } = useAuth();
  const [tab, setTab] = useState<Tab>('catalogue');
  const [version, setVersion] = useState(0);
  const actions = useMemo(() => (apis ? asRewardsActions(apis.rewards) : null), [apis]);
  return (
    <Screen scroll>
      {status === 'signed_out' ? <EmptyState title={t('home.signInTitle')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
      {apis && actions && status === 'signed_in' ? (
        <>
          <RewardsPanel key={version} actions={actions} />
          <View style={{ flexDirection: 'row', gap: spacing.sm }}>
            <Chip label={t('voucher.catalogue')} selected={tab === 'catalogue'} onPress={() => setTab('catalogue')} />
            <Chip label={t('voucher.ways')} selected={tab === 'ways'} onPress={() => setTab('ways')} />
          </View>
          {tab === 'catalogue' ? <VoucherCatalogue onChanged={() => setVersion((v) => v + 1)} /> : <WaysToEarn />}
          <HandymanInviteCard create={(d) => apis.rewards.inviteHandyman(d)} list={() => apis.rewards.myHandymanInvites()} />
        </>
      ) : null}
    </Screen>
  );
}
