import { useKeepAwake } from 'expo-keep-awake';
import { useState, type Dispatch, type SetStateAction } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { AppIcon, Chip, EmptyState } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { FoldingColumn } from './FoldingColumn';
import { listLook } from './listLook';
import { OrderCard } from './OrderCard';

/** What was tapped open or closed, per list. Kept by the screen, because its button Close Empty Tab changes it too. */
export type ListTaps = Partial<Record<StoreList, ListTap>>;
/** Is there room for one column per list? */
export const hasColumns = (width: number): boolean => width >= sizes.orderColumn * storeLists.length;

/** The lists: a tablet in landscape shows each list in its own column, and tapping a title folds the column into a narrow strip or opens it (isListOpen says what happens by itself); a narrower screen shows one at a time, picked with a chip. Rings while an order is New (unless the switch New order alarm is off), and keeps the screen on. */
export const OrderLists = ({ board, alarm, taps, setTaps, error, reload }: { board: StoreBoardView; alarm: boolean; taps: ListTaps; setTaps: Dispatch<SetStateAction<ListTaps>>; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
  useKeepAwake();
  const { width } = useWindowDimensions();
  const [shown, setShown] = useState<StoreList>('new');
  const ring = useRing(alarm && board.orders.some((o) => o.list === 'new'));
  const wide = hasColumns(width);
  const nowMs = Date.now();
  const inList = (list: StoreList) => board.orders.filter((o) => o.list === list);
  const idsIn = (list: StoreList) => inList(list).map((o) => o.id);
  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
  // The open lists share all the room the folded strips leave, so the lists always fill the screen.
  const openCount = storeLists.filter(isOpen).length;
  const openWidth = (width - sizes.button * (storeLists.length - openCount)) / Math.max(1, openCount);
  const title = (list: StoreList) => t(storeListLabel[list]);
  const label = (list: StoreList) => `${title(list)} (${inList(list).length})`;
  const empty = (list: StoreList | null) => {
    const look = listLook(list ?? 'preparing', board.kitchen);
    return (
      <View style={{ alignItems: 'center', paddingTop: spacing.xxl }}>
        <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: colors.background, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name={look.icon} size={sizes.tileIcon} color={look.accent} />
        </View>
        <EmptyState title={t('store.empty')} />
      </View>
    );
  };
  /** The cards of one list, side by side when the room allows it. The last fraction of a pixel is dropped so a row never wraps early. */
  const cards = (list: StoreList, room: number) => {
    const orders = inList(list);
    if (orders.length === 0) return empty(list);
    const perRow = Math.max(1, Math.min(orders.length, Math.floor((room + spacing.md) / (sizes.orderCard + spacing.md))));
    const { accent, soft } = listLook(list, board.kitchen);
    const cardWidth = Math.floor((room - spacing.md * (perRow - 1)) / perRow);
    return (
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', gap: spacing.md }}>
        {orders.map((o) => <View key={o.id} style={{ width: cardWidth }}><OrderCard order={o} drivers={board.drivers} nowMs={nowMs} wide={cardWidth >= sizes.orderCard * 2} accent={accent} soft={soft} onChanged={reload} /></View>)}
      </View>
    );
  };
  return (
    // A browser starts sound only after a tap, so any tap tries the ring again. Returning false lets the tap reach the button.
    <View style={{ flex: 1, backgroundColor: colors.surface, borderTopWidth: sizes.borderThin, borderColor: colors.border }} onStartShouldSetResponderCapture={() => { if (ring.failed) ring.retry(); return false; }}>
      {ring.failed || error ? (
        <View style={{ paddingHorizontal: spacing.lg, paddingTop: spacing.sm }}>
          {ring.failed ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.warning }}>{t('store.ringFailed')}</Text> : null}
          {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{t('store.offline', { reason: error })}</Text> : null}
        </View>
      ) : null}
      {wide ? (
        <View style={{ flex: 1, flexDirection: 'row' }}>
          {storeLists.map((list) => (
            <FoldingColumn key={list} title={title(list)} count={inList(list).length} label={label(list)} look={listLook(list, board.kitchen)} open={isOpen(list)} openWidth={openWidth} onToggle={() => setTaps((all) => ({ ...all, [list]: { open: !isOpen(list), ids: idsIn(list) } }))}>
              {cards(list, openWidth - spacing.md * 2)}
            </FoldingColumn>
          ))}
          {storeLists.some(isOpen) ? null : <View style={{ flex: 1, justifyContent: 'center' }}>{empty(null)}</View>}
        </View>
      ) : (
        <>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm, padding: spacing.md, backgroundColor: colors.background, borderBottomWidth: sizes.borderThin, borderColor: colors.border }}>
            {storeLists.map((list) => <Chip key={list} label={label(list)} selected={list === shown} onPress={() => setShown(list)} />)}
          </View>
          <ScrollView style={{ flex: 1, backgroundColor: listLook(shown, board.kitchen).tint }} contentContainerStyle={{ padding: spacing.md }}>{cards(shown, width - spacing.md * 2)}</ScrollView>
        </>
      )}
    </View>
  );
};
