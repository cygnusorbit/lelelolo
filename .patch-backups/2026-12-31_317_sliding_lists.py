"""Patch 317 - Kitchen / BackStore in landscape: the lists slide open and closed; plan, status and changelog.
Follows docs/MASTER_PLAN.md section 7, "Kitchen / BackStore". Pattern: the slide of ToggleSwitch (packages/ui/src/ToggleSwitch.tsx). Asked for by the user 2026-12-31. Needs patch 316.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_317_sliding_lists.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('317_sliding_lists')
p.superseded_if('apps/store/src/components/OrderLists.tsx', 'listLook', '319')

p.create('apps/store/src/components/FoldingColumn.tsx', '''import { useEffect, useRef, useState, type ReactNode } from 'react';
import { AccessibilityInfo, Animated, Pressable, ScrollView, Text, View } from 'react-native';
import { colors, minHitArea, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { AppIcon, H2 } from '@lelelolo/ui';

const SLIDE_MS = 240;

/** True when the tablet's own setting asks for less motion; the column then changes at once. */
const useReduceMotion = (): boolean => {
  const [reduce, setReduce] = useState(false);
  useEffect(() => {
    let alive = true;
    void AccessibilityInfo.isReduceMotionEnabled().then((on) => { if (alive) setReduce(on); });
    const listener = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduce);
    return () => { alive = false; listener.remove(); };
  }, []);
  return reduce;
};

/** One order list as a column that slides between its full width and a narrow strip with the title sideways. Moves like ToggleSwitch (packages/ui). */
export const FoldingColumn = ({ title, open, openWidth, onToggle, children }: { title: string; open: boolean; openWidth: number; onToggle: () => void; children: ReactNode }) => {
  const reduceMotion = useReduceMotion();
  const target = open ? openWidth : sizes.button;
  const width = useRef(new Animated.Value(target)).current;
  const shown = useRef(new Animated.Value(open ? 1 : 0)).current;
  // What the last finished slide left on screen. While it differs from `open`, both the list and the strip are drawn, one fading into the other.
  const [settled, setSettled] = useState(open);
  useEffect(() => {
    const duration = reduceMotion ? 0 : SLIDE_MS;
    const slide = Animated.parallel([
      Animated.timing(width, { toValue: target, duration, useNativeDriver: false }),
      Animated.timing(shown, { toValue: open ? 1 : 0, duration, useNativeDriver: false }),
    ]);
    slide.start(({ finished }) => { if (finished) setSettled(open); });
    return () => slide.stop();
  }, [open, target, reduceMotion, width, shown]);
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
      ) : null}
      {!open || !settled ? (
        <Animated.View pointerEvents={open ? 'none' : 'auto'} style={{ position: 'absolute', top: 0, bottom: 0, left: 0, width: sizes.button, opacity: shown.interpolate({ inputRange: [0, 1], outputRange: [1, 0] }) }}>
          <Pressable {...button} style={({ pressed }) => ({ flex: 1, paddingTop: spacing.md, alignItems: 'center', gap: spacing.md, borderRightWidth: sizes.borderThin, borderColor: colors.border, opacity: pressed ? 0.7 : 1 })}>
            <View style={{ height: minHitArea, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
            <View style={{ height: sizes.orderColumn, justifyContent: 'center', alignItems: 'center' }}>
              <Text numberOfLines={1} style={{ ...nativeText.h2, width: sizes.orderColumn, transform: [{ rotate: '90deg' }] }}>{title}</Text>
            </View>
          </Pressable>
        </Animated.View>
      ) : null}
    </Animated.View>
  );
};
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''import { useState } from 'react';
import { Pressable, ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, minHitArea, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { AppIcon, Chip, H2, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { OrderCard } from './OrderCard';
''',
'''import { useState } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { Chip, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
import { FoldingColumn } from './FoldingColumn';
import { OrderCard } from './OrderCard';
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
  const title = (list: StoreList) => `${t(storeListLabel[list])} (${inList(list).length})`;
''',
'''  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
  // The open lists share the room the folded strips leave.
  const openCount = storeLists.filter(isOpen).length;
  const openWidth = Math.min(sizes.pageForm, (width - sizes.button * (storeLists.length - openCount)) / Math.max(1, openCount));
  const title = (list: StoreList) => `${t(storeListLabel[list])} (${inList(list).length})`;
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''        <View style={{ flex: 1, flexDirection: 'row' }}>
          {storeLists.map((list) => {
            const open = isOpen(list);
            const fold = { accessibilityRole: 'button', 'aria-expanded': open, accessibilityLabel: title(list), onPress: () => setTaps((all) => ({ ...all, [list]: { open: !open, ids: idsIn(list) } })) } as const;
            return open ? (
              <ScrollView key={list} style={{ flex: 1, maxWidth: sizes.pageForm }} contentContainerStyle={{ padding: spacing.md, gap: spacing.md }}>
                <Pressable {...fold} style={({ pressed }) => ({ minHeight: minHitArea, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: spacing.sm, opacity: pressed ? 0.7 : 1 })}>
                  <View style={{ flexShrink: 1 }}><H2>{title(list)}</H2></View>
                  <AppIcon name="chevron-back" color={colors.textMuted} />
                </Pressable>
                {cards(list)}
              </ScrollView>
            ) : (
              <Pressable key={list} {...fold} style={({ pressed }) => ({ width: sizes.button, paddingTop: spacing.md, alignItems: 'center', gap: spacing.md, borderRightWidth: sizes.borderThin, borderColor: colors.border, opacity: pressed ? 0.7 : 1 })}>
                <View style={{ height: minHitArea, justifyContent: 'center' }}><AppIcon name="chevron-forward" color={colors.textMuted} /></View>
                <View style={{ height: sizes.orderColumn, justifyContent: 'center', alignItems: 'center' }}>
                  <Text numberOfLines={1} style={{ ...nativeText.h2, width: sizes.orderColumn, transform: [{ rotate: '90deg' }] }}>{title(list)}</Text>
                </View>
              </Pressable>
            );
          })}
          {storeLists.some(isOpen) ? null : <View style={{ flex: 1, padding: spacing.lg }}><Muted>{t('store.empty')}</Muted></View>}
''',
'''        <View style={{ flex: 1, flexDirection: 'row' }}>
          {storeLists.map((list) => (
            <FoldingColumn key={list} title={title(list)} open={isOpen(list)} openWidth={openWidth} onToggle={() => setTaps((all) => ({ ...all, [list]: { open: !isOpen(list), ids: idsIn(list) } }))}>
              {cards(list)}
            </FoldingColumn>
          ))}
          {storeLists.some(isOpen) ? null : <View style={{ flex: 1, padding: spacing.lg }}><Muted>{t('store.empty')}</Muted></View>}
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it; by itself an empty list is folded, a list with orders is open, and Declined is always folded. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; by itself an empty list is folded, a list with orders is open, and Declined is always folded. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114, NOT yet applied to TEST; until then the list stays empty): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold (patch 316): empty lists and Declined by themselves, any list by tapping its title. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out. Not yet seen there: the ring by ear, Assign, handing over a pickup.
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114, NOT yet applied to TEST; until then the list stays empty): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out. Not yet seen there: the ring by ear, Assign, handing over a pickup.
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: tap a list's title to fold it into a narrow strip or open it. Empty lists fold by themselves, Declined is always folded; a folded list opens when another order arrives in it (patch 316).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: a list slides open and closed (not when the tablet is set to reduce motion) (patch 317).
  2026-12-31  Kitchen / BackStore in landscape: tap a list's title to fold it into a narrow strip or open it. Empty lists fold by themselves, Declined is always folded; a folded list opens when another order arrives in it (patch 316).
''')

p.apply()
