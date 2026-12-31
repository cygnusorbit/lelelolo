"""Patch 319 - Kitchen / BackStore new look: open lists fill the width, lines, an icon and colour per list, order cards with sections; plan, status and changelog.
Follows docs/MASTER_PLAN.md section 7, "Kitchen / BackStore", with the shared pieces of packages/ui and packages/tokens. Asked for by the user 2026-12-31. Needs patch 318.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_319_kitchen_look.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('319_kitchen_look')

p.create('apps/store/src/components/listLook.ts', '''import { colors, mixHex } from '@lelelolo/tokens';
import type { StoreList } from '@lelelolo/types';
import type { IconName } from '@lelelolo/ui';

/** The icon and colour of each list, so staff know a list from across the kitchen. A function, because an admin's palette can change the colours. */
export const listLook = (list: StoreList, kitchen: boolean): { icon: IconName; accent: string; soft: string } => {
  const look = {
    new: { icon: 'notifications-outline', accent: colors.primaryInk },
    preparing: { icon: kitchen ? 'restaurant-outline' : 'cube-outline', accent: colors.warning },
    ready: { icon: 'bag-handle-outline', accent: colors.success },
    on_my_way: { icon: 'bicycle-outline', accent: colors.sponsored },
    declined: { icon: 'close-circle-outline', accent: colors.textMuted },
  } as const satisfies Record<StoreList, { icon: IconName; accent: string }>;
  const { icon, accent } = look[list];
  return { icon, accent, soft: mixHex(accent, colors.background, 0.88) };
};
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''import { AccessibilityInfo, Animated, Pressable, ScrollView, Text, View } from 'react-native';
import { colors, minHitArea, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { AppIcon, H2 } from '@lelelolo/ui';

''',
'''import { AccessibilityInfo, Animated, Pressable, ScrollView, Text, View } from 'react-native';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { AppIcon, CountBadge, H2, type IconName } from '@lelelolo/ui';

''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''
/** One order list as a column that slides between its full width and a narrow strip with the title sideways. Moves like ToggleSwitch (packages/ui). */
export const FoldingColumn = ({ title, open, openWidth, onToggle, children }: { title: string; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode }) => {
  const reduceMotion = useReduceMotion();
''',
'''
type FoldingColumnProps = { title: string; count: number; label: string; look: { icon: IconName; accent: string; soft: string }; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode };

/** One order list as a column that slides between its full width and a narrow strip with the title sideways. Moves like ToggleSwitch (packages/ui). */
export const FoldingColumn = ({ title, count, label, look, open, openWidth, onToggle, children }: FoldingColumnProps) => {
  const reduceMotion = useReduceMotion();
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''  }, [open, target, reduceMotion, width, shown]);
  const button = { accessibilityRole: 'button', 'aria-expanded': open, accessibilityLabel: title, onPress: onToggle } as const;
  return (
    <Animated.View style={{ width, overflow: 'hidden' }}>
      {open || settled ? (
        <Animated.View pointerEvents={open ? 'auto' : 'none'} style={{ flex: 1, width: openWidth, opacity: shown }}>
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md, gap: spacing.md }}>
            <Pressable {...button} style={({ pressed }) => ({ minHeight: minHitArea, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.sm, opacity: pressed ? 0.7 : 1 })}>
              <View style={{ flexShrink: 1 }}><H2>{title}</H2></View>
              <AppIcon name="chevron-back" color={colors.textMuted} />
            </Pressable>
            {children}
          </ScrollView>
        </Animated.View>
''',
'''  }, [open, target, reduceMotion, width, shown]);
  const button = { accessibilityRole: 'button', 'aria-expanded': open, accessibilityLabel: label, onPress: onToggle } as const;
  const icon = (
    <View style={{ width: sizes.rowIcon, height: sizes.rowIcon, borderRadius: radius.pill, backgroundColor: look.soft, alignItems: 'center', justifyContent: 'center' }}>
      <AppIcon name={look.icon} color={look.accent} />
    </View>
  );
  return (
    <Animated.View style={{ width, overflow: 'hidden', borderRightWidth: sizes.borderThin, borderColor: colors.border }}>
      <View style={{ height: spacing.xs, backgroundColor: look.accent }} />
      {open || settled ? (
        <Animated.View pointerEvents={open ? 'auto' : 'none'} style={{ flex: 1, width: openWidth, opacity: shown }}>
          <Pressable {...button} style={({ pressed }) => ({ minHeight: sizes.button, paddingHorizontal: spacing.md, flexDirection: 'row', alignItems: 'center', gap: spacing.sm, backgroundColor: pressed ? colors.surface : colors.background, borderBottomWidth: sizes.borderThin, borderColor: colors.border })}>
            {openWidth >= sizes.orderCard ? icon : null}
            <View style={{ flex: 1 }}><H2 numberOfLines={1}>{title}</H2></View>
            {count > 0 ? <CountBadge n={count} /> : null}
            <AppIcon name="chevron-back" color={colors.textMuted} />
          </Pressable>
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md }}>{children}</ScrollView>
        </Animated.View>
''')

p.replace_once('apps/store/src/components/FoldingColumn.tsx',
'''      {!open || !settled ? (
        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, paddingTop: spacing.md, alignItems: 'center', gap: spacing.md, borderRightWidth: sizes.borderThin, borderColor: colors.border, opacity: pressed ? 0.7 : 1 })}>
            <View style={{ height: minHitArea, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
            <View style={{ height: sizes.orderColumn, justifyContent: 'center', alignItems: 'center' }}>
              <Text numberOfLines={1} style={{ ...nativeText.h2, width: sizes.orderColumn, transform: [{ rotate: '90deg' }] }}>{title}</Text>
            </View>
''',
'''      {!open || !settled ? (
        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: spacing.xs, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, alignItems: 'center', gap: spacing.md, backgroundColor: pressed ? colors.surface : colors.background })}>
            <View style={{ height: sizes.button, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
            {icon}
            {count > 0 ? <CountBadge n={count} /> : null}
            <View style={{ height: sizes.orderColumn, justifyContent: 'center', alignItems: 'center' }}>
              <Text numberOfLines={1} style={{ ...nativeText.h3, width: sizes.orderColumn, transform: [{ rotate: '90deg' }] }}>{title}</Text>
            </View>
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { bookingId, Button, Card, confirmAction, H2, H3, Muted } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
''',
'''import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { AppIcon, bookingId, Button, cardBoxStyle, confirmAction, H2, H3, Muted } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''
/** One order in one of the lists, with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; onChanged: () => Promise<void> }) => {
  const t = useT();
''',
'''
/** One order in one of the lists: number, way and waiting time on top, the items, then the buttons (under the items, or beside them on a wide card), with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, wide, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; wide: boolean; onChanged: () => Promise<void> }) => {
  const t = useT();
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''  const driver = drivers.find((d) => d.driverId === order.driverId);
  return (
    <Card>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', columnGap: spacing.sm }}>
        <H2>{bookingId(order.id)}</H2>
        <Muted>{order.declinedAtMs === null ? t('store.waiting', { count: minutesSince(order.createdAtMs, nowMs) }) : t('store.declinedAgo', { count: minutesSince(order.declinedAtMs, nowMs) })}</Muted>
      </View>
      <Muted>{t(pickup ? 'store.pickup' : 'store.delivery')}{order.list === 'on_my_way' ? ` · ${statusLabel[order.status]}` : ''}</Muted>
      {order.items.map((i, n) => (
        <View key={n}>
          <H3>{i.quantity} × {i.title}</H3>
          {i.choices ? <Muted>{i.choices}</Muted> : null}
        </View>
      ))}
      {order.collectMinor !== null ? <Text style={{ ...nativeText.body }}>{t('store.collect', { amount: formatMoney(order.collectMinor, order.currency) })}</Text> : null}
      {order.list === 'new' ? (
        <>
          <Button label={t('action.accept')} disabled={busy} onPress={() => { void run(apis.store.answer(order.id, true)); }} />
          <Button label={t('action.decline')} variant="secondary" disabled={busy} onPress={() => { void decline(); }} />
        </>
      ) : null}
      {order.list !== 'new' && order.list !== 'declined' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
      {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
      {order.list === 'preparing' ? <Button label={t('order.status.ready')} disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, true)); }} /> : null}
      {order.list === 'ready' && pickup ? <HandOver order={order} onChanged={onChanged} /> : null}
      {order.list === 'ready' && accepted ? <Button label={t('store.preparing')} variant="secondary" disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, false)); }} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {assigning ? <AssignSheet order={order} drivers={drivers} onChanged={onChanged} onClose={() => setAssigning(false)} /> : null}
    </Card>
  );
''',
'''  const driver = drivers.find((d) => d.driverId === order.driverId);
  const line = { borderColor: colors.border };
  const time = order.declinedAtMs === null ? t('store.waiting', { count: minutesSince(order.createdAtMs, nowMs) }) : t('store.declinedAgo', { count: minutesSince(order.declinedAtMs, nowMs) });
  return (
    <View style={{ ...cardBoxStyle(), padding: 0, gap: 0, overflow: 'hidden' }}>
      <View style={{ ...line, borderBottomWidth: sizes.borderThin, flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: spacing.md, rowGap: spacing.xs, padding: spacing.md }}>
        <H2>{bookingId(order.id)}</H2>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, paddingHorizontal: spacing.sm, paddingVertical: spacing.xs, borderRadius: radius.pill, backgroundColor: colors.primarySoft }}>
          <AppIcon name={pickup ? 'bag-handle-outline' : 'bicycle-outline'} color={colors.primaryInk} />
          <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t(pickup ? 'store.pickup' : 'store.delivery')}{order.list === 'on_my_way' ? ` · ${statusLabel[order.status]}` : ''}</Text>
        </View>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, marginLeft: 'auto' }}>
          <AppIcon name="time-outline" color={colors.textMuted} />
          <Muted>{time}</Muted>
        </View>
      </View>
      <View style={{ flexDirection: wide ? 'row' : 'column' }}>
        <View style={{ flex: wide ? 1 : undefined }}>
          {order.items.map((i, n) => (
            <View key={n} style={{ ...line, borderTopWidth: n === 0 ? 0 : sizes.borderThin, flexDirection: 'row', gap: spacing.md, padding: spacing.md }}>
              <View style={{ minWidth: sizes.rowIcon, minHeight: sizes.rowIcon, borderRadius: radius.sm, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
                <H3>{i.quantity}×</H3>
              </View>
              <View style={{ flex: 1, justifyContent: 'center' }}>
                <H3>{i.title}</H3>
                {i.choices ? <Muted>{i.choices}</Muted> : null}
              </View>
            </View>
          ))}
          {order.collectMinor !== null ? (
            <View style={{ ...line, borderTopWidth: sizes.borderThin, borderBottomWidth: wide ? sizes.borderThin : 0, flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.md }}>
              <View style={{ width: sizes.rowIcon, alignItems: 'center' }}><AppIcon name="cash-outline" color={colors.success} /></View>
              <Text style={{ ...nativeText.h3, flex: 1 }}>{t('store.collect', { amount: formatMoney(order.collectMinor, order.currency) })}</Text>
            </View>
          ) : null}
        </View>
        {order.list === 'declined' ? null : (
          <View style={{ ...line, borderTopWidth: wide ? 0 : sizes.borderThin, borderLeftWidth: wide ? sizes.borderThin : 0, width: wide ? sizes.orderCard : undefined, gap: spacing.sm, padding: spacing.md }}>
            {order.list === 'new' ? (
              <>
                <Button label={t('action.accept')} disabled={busy} onPress={() => { void run(apis.store.answer(order.id, true)); }} />
                <Button label={t('action.decline')} variant="secondary" disabled={busy} onPress={() => { void decline(); }} />
              </>
            ) : null}
            {order.list !== 'new' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
            {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
            {order.list === 'preparing' ? <Button label={t('order.status.ready')} disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, true)); }} /> : null}
            {order.list === 'ready' && pickup ? <HandOver order={order} onChanged={onChanged} /> : null}
            {order.list === 'ready' && accepted ? <Button label={t('store.preparing')} variant="secondary" disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, false)); }} /> : null}
            {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
          </View>
        )}
      </View>
      {assigning ? <AssignSheet order={order} drivers={drivers} onChanged={onChanged} onClose={() => setAssigning(false)} /> : null}
    </View>
  );
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { Chip, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { FoldingColumn } from './FoldingColumn';
import { OrderCard } from './OrderCard';
''',
'''import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { AppIcon, Chip, EmptyState } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { FoldingColumn } from './FoldingColumn';
import { listLook } from './listLook';
import { OrderCard } from './OrderCard';
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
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
''',
'''  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
  // The open lists share all the room the folded strips leave, so the lists always fill the screen.
  const openCount = storeLists.filter(isOpen).length;
  const openWidth = (width - sizes.button * (storeLists.length - openCount)) / Math.max(1, openCount);
  const title = (list: StoreList) => t(storeListLabel[list]);
  const label = (list: StoreList) => `${title(list)} (${inList(list).length})`;
  const empty = (list: StoreList | null) => {
    const look = listLook(list ?? 'preparing', board.kitchen);
    return (
      <View style={{ alignItems: 'center', paddingTop: spacing.xxl }}>
        <View style={{ width: sizes.avatarSmall, height: sizes.avatarSmall, borderRadius: radius.pill, backgroundColor: look.soft, alignItems: 'center', justifyContent: 'center' }}>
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
    const cardWidth = Math.floor((room - spacing.md * (perRow - 1)) / perRow);
    return (
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', gap: spacing.md }}>
        {orders.map((o) => <View key={o.id} style={{ width: cardWidth }}><OrderCard order={o} drivers={board.drivers} nowMs={nowMs} wide={cardWidth >= sizes.orderCard * 2} onChanged={reload} /></View>)}
      </View>
    );
  };
  return (
    // A browser starts sound only after a tap, so any tap tries the ring again. Returning false lets the tap reach the button.
    <View style={{ flex: 1, backgroundColor: colors.surface, borderTopWidth: sizes.borderThin, borderColor: colors.border }} onStartShouldSetResponderCapture={() => { if (ring.failed) ring.retry(); return false; }}>
      {ring.failed || error ? (
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''          {storeLists.map((list) => (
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
''',
'''          {storeLists.map((list) => (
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
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md }}>{cards(shown, width - spacing.md * 2)}</ScrollView>
        </>
      )}
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; by itself an empty list is folded, a list with orders is open, and Declined is always folded. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; the open lists together always fill the width of the screen, and each list has its own icon and colour; by itself an empty list is folded, a list with orders is open, and Declined is always folded. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out. Not yet seen there: the ring by ear, Assign, handing over a pickup.
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''')

p.replace_once('packages/tokens/src/index.ts',
'''  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, button: 56, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128, orderColumn: 200,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
''',
'''  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, button: 56, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128, orderColumn: 200, orderCard: 280,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: a list slides open and closed (not when the tablet is set to reduce motion) (patch 317).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore new look: open lists fill the whole width, lines between the lists, an icon, colour and count per list, order cards with sections; a single order uses the full width with its buttons on the right (patch 319).
  2026-12-31  Kitchen / BackStore in landscape: a list slides open and closed (not when the tablet is set to reduce motion) (patch 317).
''')

p.apply()
