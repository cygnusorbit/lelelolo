import { Redirect, Stack, useRouter } from 'expo-router';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { EmptyState, HeaderButton, Screen } from '@lelelolo/ui';
import { Jobs } from '../src/components/Jobs';
import { TeamJoinOffer } from '../src/components/TeamJoinOffer';
import { useAuth } from '../src/state/AuthProvider';
import { useMyTeam } from '../src/state/useMyTeam';

/** Home of the Driver app: the driver's jobs, or, for someone on no Team yet, the invitations waiting for them. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const { status } = useAuth();
  const { team, error, reload } = useMyTeam();
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  return (
    <Screen scroll>
      <Stack.Screen options={{ headerRight: () => <HeaderButton icon="person-circle-outline" label={t('tab.account')} onPress={() => router.push('/account')} /> }} />
      {status === 'unconfigured' ? <EmptyState title={t('signin.notSetUp')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {team === undefined && !error && status !== 'unconfigured' ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {team ? <Jobs team={team} onLeft={reload} /> : null}
      {team === null ? <><TeamJoinOffer onJoined={reload} /><EmptyState title={t('driver.noTeam')} help={t('driver.noTeamHelp')} /></> : null}
    </Screen>
  );
}
