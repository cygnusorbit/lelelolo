import { Redirect, Stack, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, useWindowDimensions } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, sizes } from '@lelelolo/tokens';
import { isListOpen, storeLists } from '@lelelolo/types';
import { Button, HeaderButton, Screen, ToggleSwitch } from '@lelelolo/ui';
import { JoinShop } from '../src/components/JoinShop';
import { hasColumns, OrderLists, type ListTaps } from '../src/components/OrderLists';
import { TopBar } from '../src/components/TopBar';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';

/** Kitchen (restaurants) or BackStore (shops): the order lists of the one shop this person works for, with the switch New order alarm at the top left and, beside Settings, Close Empty Tab.
 * The switch is not remembered on purpose: opening the app again turns the alarm back on, so a forgotten switch cannot hide orders for days. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const { status } = useAuth();
  const { board, invites, error, reload } = useStoreBoard();
  const { width } = useWindowDimensions();
  const [alarm, setAlarm] = useState(true);
  const [taps, setTaps] = useState<ListTaps>({});
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  const name = board ? `${t(board.kitchen ? 'store.kitchen' : 'store.backstore')} · ${board.shopName}` : t('store.titleBoth');
  // Empty lists that someone opened by hand; forgetting those taps folds them again.
  const openAndEmpty = storeLists.filter((list) => board?.orders.every((o) => o.list !== list) && isListOpen(list, [], taps[list]));
  const closeEmpty = () => setTaps((all) => Object.fromEntries(Object.entries(all).filter(([list]) => !openAndEmpty.some((l) => l === list))));
  const right = (
    <>
      {board && hasColumns(width) ? <Button size="small" variant="secondary" label={t('store.closeEmpty')} disabled={openAndEmpty.length === 0} onPress={closeEmpty} /> : null}
      <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} />
    </>
  );
  const left = board ? <ToggleSwitch icon={alarm ? 'notifications' : 'notifications-off-outline'} label={t('store.alarm')} value={alarm} onValueChange={setAlarm} /> : null;
  return (
    <>
      <Stack.Screen options={{ title: name, header: () => <TopBar title={name} left={left} right={right} narrow={width < sizes.pageNarrow} /> }} />
      {board ? <OrderLists board={board} alarm={alarm} taps={taps} setTaps={setTaps} error={error} reload={reload} />
        : board === null ? <JoinShop invites={invites} error={error} reload={reload} />
        : <Screen><Text style={{ ...(error ? nativeText.error : nativeText.bodyMuted) }}>{error ?? t(status === 'unconfigured' ? 'signin.notSetUp' : 'common.loading')}</Text></Screen>}
    </>
  );
}
