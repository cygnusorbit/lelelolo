import { useKeepAwake } from 'expo-keep-awake';
import { useState } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { Chip, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { FoldingColumn } from './FoldingColumn';
import { OrderCard } from './OrderCard';

/** The lists: a tablet in landscape shows each list in its own column, and tapping a title folds the column into a narrow strip or opens it (isListOpen says what happens by itself); a narrower screen shows one at a time, picked with a chip. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
  useKeepAwake();
  const { width } = useWindowDimensions();
  const [shown, setShown] = useState<StoreList>('new');
  const [taps, setTaps] = useState<Partial<Record<StoreList, ListTap>>>({});
  const ring = useRing(board.orders.some((o) => o.list === 'new'));
  const wide = width >= sizes.orderColumn * storeLists.length;
  const nowMs = Date.now();
  const inList = (list: StoreList) => board.orders.filter((o) => o.list === list);
  const idsIn = (list: StoreList) => inList(list).map((o) => o.id);
  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
  // The open lists share the room the folded strips leave.
  const openCount = storeLists.filter(isOpen).length;
  const openWidth = Math.min(sizes.pageForm, (width - sizes.button * (storeLists.length - openCount)) / Math.max(1, openCount));
  const title = (list: StoreList) => `${t(storeListLabel[list])} (${inList(list).length})`;
  const cards = (list: StoreList) => (inList(list).length === 0
    ? <Muted>{t('store.empty')}</Muted>
    : inList(list).map((o) => <OrderCard key={o.id} order={o} drivers={board.drivers} nowMs={nowMs} onChanged={reload} />));
  return (
    // A browser starts sound only after a tap, so any tap tries the ring again. Returning false lets the tap reach the button.
    <View style={{ flex: 1, backgroundColor: colors.background }} onStartShouldSetResponderCapture={() => { if (ring.failed) ring.retry(); return false; }}>
      {ring.failed || error ? (
        <View style={{ paddingHorizontal: spacing.lg, paddingTop: spacing.sm }}>
          {ring.failed ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.warning }}>{t('store.ringFailed')}</Text> : null}
          {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{t('store.offline', { reason: error })}</Text> : null}
        </View>
      ) : null}
      {wide ? (
        <View style={{ flex: 1, flexDirection: 'row' }}>
          {storeLists.map((list) => (
            <FoldingColumn key={list} title={title(list)} open={isOpen(list)} openWidth={openWidth} onToggle={() => setTaps((all) => ({ ...all, [list]: { open: !isOpen(list), ids: idsIn(list) } }))}>
              {cards(list)}
            </FoldingColumn>
          ))}
          {storeLists.some(isOpen) ? null : <View style={{ flex: 1, padding: spacing.lg }}><Muted>{t('store.empty')}</Muted></View>}
        </View>
      ) : (
        <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.lg, gap: spacing.md }}>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {storeLists.map((list) => <Chip key={list} label={title(list)} selected={list === shown} onPress={() => setShown(list)} />)}
          </View>
          {cards(shown)}
        </ScrollView>
      )}
    </View>
  );
};
