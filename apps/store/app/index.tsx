import { Redirect, Stack, useRouter } from 'expo-router';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { HeaderButton, Screen } from '@lelelolo/ui';
import { JoinShop } from '../src/components/JoinShop';
import { OrderLists } from '../src/components/OrderLists';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';

/** Kitchen (restaurants) or BackStore (shops): the order lists of the one shop this person works for. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const { status } = useAuth();
  const { board, invites, error, reload } = useStoreBoard();
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  const name = board ? `${t(board.kitchen ? 'store.kitchen' : 'store.backstore')} · ${board.shopName}` : t('store.titleBoth');
  return (
    <>
      <Stack.Screen options={{ title: name, headerRight: () => <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} /> }} />
      {board ? <OrderLists board={board} error={error} reload={reload} />
        : board === null ? <JoinShop invites={invites} error={error} reload={reload} />
        : <Screen><Text style={{ ...(error ? nativeText.error : nativeText.bodyMuted) }}>{error ?? t(status === 'unconfigured' ? 'signin.notSetUp' : 'common.loading')}</Text></Screen>}
    </>
  );
}
