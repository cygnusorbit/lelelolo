import { useKeepAwake } from 'expo-keep-awake';
import { useState } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { storeListLabel, storeLists, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { Chip, H2, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { OrderCard } from './OrderCard';

/** The four lists: side by side on a wide tablet, one at a time (picked with a chip) on a narrow screen. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
  useKeepAwake();
  const { width } = useWindowDimensions();
  const [shown, setShown] = useState<StoreList>('new');
  const ring = useRing(board.orders.some((o) => o.list === 'new'));
  const wide = width >= sizes.railCard * storeLists.length;
  const nowMs = Date.now();
  const inList = (list: StoreList) => board.orders.filter((o) => o.list === list);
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
            <ScrollView key={list} style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md, gap: spacing.md }}>
              <H2>{title(list)}</H2>
              {cards(list)}
            </ScrollView>
          ))}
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
