"""Patch 323 - Kitchen / BackStore: button Close Empty Tab beside Settings; plan (Names table and section 7), status and changelog. Asked for by the user 2026-12-31. Needs patch 322.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_323_close_empty_tab.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('323_close_empty_tab')
p.superseded_if('apps/store/app/index.tsx', 'TopBar', '324')

p.replace_once('apps/store/app/index.tsx',
'''import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { HeaderButton, Screen, ToggleSwitch } from '@lelelolo/ui';
import { JoinShop } from '../src/components/JoinShop';
import { OrderLists } from '../src/components/OrderLists';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';

/** Kitchen (restaurants) or BackStore (shops): the order lists of the one shop this person works for, with the switch New order alarm at the top left.
 * The switch is not remembered on purpose: opening the app again turns the alarm back on, so a forgotten switch cannot hide orders for days. */
''',
'''import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeLists } from '@lelelolo/types';
import { Button, HeaderButton, Screen, ToggleSwitch } from '@lelelolo/ui';
import { JoinShop } from '../src/components/JoinShop';
import { hasColumns, OrderLists, type ListTaps } from '../src/components/OrderLists';
import { useAuth, useStoreBoard } from '../src/state/AuthProvider';

/** Kitchen (restaurants) or BackStore (shops): the order lists of the one shop this person works for, with the switch New order alarm at the top left and, beside Settings, Close Empty Tab.
 * The switch is not remembered on purpose: opening the app again turns the alarm back on, so a forgotten switch cannot hide orders for days. */
''')

p.replace_once('apps/store/app/index.tsx',
'''  const [alarm, setAlarm] = useState(true);
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  const name = board ? `${t(board.kitchen ? 'store.kitchen' : 'store.backstore')} · ${board.shopName}` : t('store.titleBoth');
  const inHeader = width >= sizes.pageNarrow; // on a phone the title needs that room, so the switch sits just under it
''',
'''  const [alarm, setAlarm] = useState(true);
  const [taps, setTaps] = useState<ListTaps>({});
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  const name = board ? `${t(board.kitchen ? 'store.kitchen' : 'store.backstore')} · ${board.shopName}` : t('store.titleBoth');
  // Empty lists that someone opened by hand; forgetting those taps folds them again.
  const openAndEmpty = storeLists.filter((list) => board?.orders.every((o) => o.list !== list) && isListOpen(list, [], taps[list]));
  const closeEmpty = () => setTaps((all) => Object.fromEntries(Object.entries(all).filter(([list]) => !openAndEmpty.some((l) => l === list))));
  const inHeader = width >= sizes.pageNarrow; // on a phone the title needs that room, so the switch sits just under it
''')

p.replace_once('apps/store/app/index.tsx',
'''    <>
      <Stack.Screen options={{ title: name, headerLeft: board && inHeader ? () => <View style={{ paddingHorizontal: spacing.md }}>{alarmSwitch}</View> : undefined, headerRight: () => <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} /> }} />
      {board && !inHeader ? <View style={{ alignItems: 'flex-start', paddingHorizontal: spacing.md, backgroundColor: colors.background }}>{alarmSwitch}</View> : null}
      {board ? <OrderLists board={board} alarm={alarm} error={error} reload={reload} />
        : board === null ? <JoinShop invites={invites} error={error} reload={reload} />
''',
'''    <>
      <Stack.Screen options={{ title: name, headerLeft: board && inHeader ? () => <View style={{ paddingHorizontal: spacing.md }}>{alarmSwitch}</View> : undefined, headerRight: () => (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
          {board && hasColumns(width) ? <Button size="small" variant="secondary" label={t('store.closeEmpty')} disabled={openAndEmpty.length === 0} onPress={closeEmpty} /> : null}
          <HeaderButton icon="settings-outline" label={t('plat.settings')} onPress={() => router.push('/settings')} />
        </View>
      ) }} />
      {board && !inHeader ? <View style={{ alignItems: 'flex-start', paddingHorizontal: spacing.md, backgroundColor: colors.background }}>{alarmSwitch}</View> : null}
      {board ? <OrderLists board={board} alarm={alarm} taps={taps} setTaps={setTaps} error={error} reload={reload} />
        : board === null ? <JoinShop invites={invites} error={error} reload={reload} />
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''import { useKeepAwake } from 'expo-keep-awake';
import { useState } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
''',
'''import { useKeepAwake } from 'expo-keep-awake';
import { useState, type Dispatch, type SetStateAction } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''
/** The lists: a tablet in landscape shows each list in its own column, and tapping a title folds the column into a narrow strip or opens it (isListOpen says what happens by itself); a narrower screen shows one at a time, picked with a chip. Rings while an order is New (unless the switch New order alarm is off), and keeps the screen on. */
export const OrderLists = ({ board, alarm, error, reload }: { board: StoreBoardView; alarm: boolean; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
''',
'''
/** What was tapped open or closed, per list. Kept by the screen, because its button Close Empty Tab changes it too. */
export type ListTaps = Partial<Record<StoreList, ListTap>>;
/** Is there room for one column per list? */
export const hasColumns = (width: number): boolean => width >= sizes.orderColumn * storeLists.length;

/** The lists: a tablet in landscape shows each list in its own column, and tapping a title folds the column into a narrow strip or opens it (isListOpen says what happens by itself); a narrower screen shows one at a time, picked with a chip. Rings while an order is New (unless the switch New order alarm is off), and keeps the screen on. */
export const OrderLists = ({ board, alarm, taps, setTaps, error, reload }: { board: StoreBoardView; alarm: boolean; taps: ListTaps; setTaps: Dispatch<SetStateAction<ListTaps>>; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''  const [shown, setShown] = useState<StoreList>('new');
  const [taps, setTaps] = useState<Partial<Record<StoreList, ListTap>>>({});
  const ring = useRing(alarm && board.orders.some((o) => o.list === 'new'));
  const wide = width >= sizes.orderColumn * storeLists.length;
  const nowMs = Date.now();
''',
'''  const [shown, setShown] = useState<StoreList>('new');
  const ring = useRing(alarm && board.orders.some((o) => o.list === 'new'));
  const wide = hasColumns(width);
  const nowMs = Date.now();
''')

p.replace_once('docs/MASTER_PLAN.md',
'''| **New order alarm** | Kitchen / BackStore: the slide toggle at the top left that turns the ringing for New orders off and on | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Declined** | Kitchen / BackStore: the list of orders the shop declined while they were New, kept for 24 hours, read only | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built (migration 0114) |
''',
'''| **New order alarm** | Kitchen / BackStore: the slide toggle at the top left that turns the ringing for New orders off and on | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Close Empty Tab** | Kitchen / BackStore in landscape: the button beside Settings that folds every empty list someone opened by hand | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built |
| **Declined** | Kitchen / BackStore: the list of orders the shop declined while they were New, kept for 24 hours, read only | "Kitchen / BackStore" (section 7); named by the user 2026-12-31; built (migration 0114) |
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it (the slide toggle **New order alarm**, top left, turns the sound and vibration off; opening the app again turns it back on); then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; the open lists together always fill the width of the screen, and each list has its own icon and colour; by itself an empty list is folded, a list with orders is open, and Declined is always folded. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it (the slide toggle **New order alarm**, top left, turns the sound and vibration off; opening the app again turns it back on); then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; the open lists together always fill the width of the screen, and each list has its own icon and colour; by itself an empty list is folded, a list with orders is open, and Declined is always folded; the button **Close Empty Tab** beside Settings folds the empty lists that were opened by hand. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list, a tint per list (321), the slide toggle New order alarm (322). Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list, a tint per list (321), the slide toggle New order alarm (322), the button Close Empty Tab (323). Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''')

p.replace_once('packages/i18n/src/messages/en.ts',
'''  'store.alarm': 'New order alarm',
  'store.declined': 'Declined',
''',
'''  'store.alarm': 'New order alarm',
  'store.closeEmpty': 'Close Empty Tab',
  'store.declined': 'Declined',
''')

p.replace_once('packages/i18n/src/messages/th.ts',
'''  'store.alarm': 'เสียงเตือนออเดอร์ใหม่',
  'store.declined': 'ปฏิเสธแล้ว',
''',
'''  'store.alarm': 'เสียงเตือนออเดอร์ใหม่',
  'store.closeEmpty': 'ปิดแท็บที่ว่าง',
  'store.declined': 'ปฏิเสธแล้ว',
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patch 323).
  2026-12-31  Kitchen / BackStore: slide toggle New order alarm at the top left turns the sound and vibration for New orders off; opening the app again turns it back on (patch 322).
''')

p.apply()
