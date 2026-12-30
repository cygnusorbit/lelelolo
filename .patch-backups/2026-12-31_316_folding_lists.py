"""Patch 316 - Kitchen / BackStore in landscape: lists fold into a narrow strip (empty ones and Declined by themselves); plan, status, changelog and checklist.
Follows docs/MASTER_PLAN.md section 7, "Kitchen / BackStore". Pattern: the questions in the Help Centre (packages/ui/src/AccountViews.tsx). Asked for by the user 2026-12-31. Needs patch 315.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_316_folding_lists.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('316_folding_lists')
p.superseded_if('apps/store/src/components/OrderLists.tsx', 'FoldingColumn', '317')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''import { useState } from 'react';
import { ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { storeListLabel, storeLists, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { Chip, H2, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
''',
'''import { useState } from 'react';
import { Pressable, ScrollView, Text, useWindowDimensions, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, minHitArea, nativeText, sizes, spacing } from '@lelelolo/tokens';
import { isListOpen, storeListLabel, storeLists, type ListTap, type StoreBoardView, type StoreList } from '@lelelolo/types';
import { AppIcon, Chip, H2, Muted } from '@lelelolo/ui';
import { useRing } from '../state/useRing';
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''
/** The lists: a tablet in landscape shows each list in its own column; a narrower screen shows one at a time, picked with a chip. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
''',
'''
/** The lists: a tablet in landscape shows each list in its own column, and tapping a title folds the column into a narrow strip or opens it (isListOpen says what happens by itself); a narrower screen shows one at a time, picked with a chip. Rings while an order is New, and keeps the screen on. */
export const OrderLists = ({ board, error, reload }: { board: StoreBoardView; error: string | null; reload: () => Promise<void> }) => {
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''  const [shown, setShown] = useState<StoreList>('new');
  const ring = useRing(board.orders.some((o) => o.list === 'new'));
''',
'''  const [shown, setShown] = useState<StoreList>('new');
  const [taps, setTaps] = useState<Partial<Record<StoreList, ListTap>>>({});
  const ring = useRing(board.orders.some((o) => o.list === 'new'));
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''  const inList = (list: StoreList) => board.orders.filter((o) => o.list === list);
  const title = (list: StoreList) => `${t(storeListLabel[list])} (${inList(list).length})`;
''',
'''  const inList = (list: StoreList) => board.orders.filter((o) => o.list === list);
  const idsIn = (list: StoreList) => inList(list).map((o) => o.id);
  const isOpen = (list: StoreList) => isListOpen(list, idsIn(list), taps[list]);
  const title = (list: StoreList) => `${t(storeListLabel[list])} (${inList(list).length})`;
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''        <View style={{ flex: 1, flexDirection: 'row' }}>
          {storeLists.map((list) => (
            <ScrollView key={list} style={{ flex: 1 }} contentContainerStyle={{ padding: spacing.md, gap: spacing.md }}>
              <H2>{title(list)}</H2>
              {cards(list)}
            </ScrollView>
          ))}
        </View>
''',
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
        </View>
''')

p.replace_once('docs/MASTER_PLAN.md',
'''
Status: draft for approval · Last updated 2026-12-31 (Kitchen / BackStore has a Declined list; vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''',
'''
Status: draft for approval · Last updated 2026-12-31 (Kitchen / BackStore has a Declined list and lists that fold; vendors can be restaurants and supermarkets; Services and Products are separate; Franchise control with Vendor rules; Kitchen / BackStore app; Foundation first: Country basics moved into Release 1; free public beta added; who-uses-what, slide toggles, open decisions and build status added; development environment, dependency pins and test results added)

''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time (both decided 2026-12-31 by the user).

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it; then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it; by itself an empty list is folded, a list with orders is open, and Declined is always folded. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114, NOT yet applied to TEST; until then the list stays empty): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out. Not yet seen there: the ring by ear, Assign, handing over a pickup.
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114, NOT yet applied to TEST; until then the list stays empty): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold (patch 316): empty lists and Declined by themselves, any list by tapping its title. Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out. Not yet seen there: the ring by ear, Assign, handing over a pickup.
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''')

p.replace_once('docs/TEST_CHECKLIST.md',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
98. [ ] Kitchen / BackStore (migration 0113 on TEST first; npm install; a tablet or Simulator build with bash scripts/dev-store-build.sh): Website, Categories: switch Restaurant on for a food category. Vendor app, Team: Invite shop staff with a second phone number. Tablet: sign in with it, tap Join shop: the title says Kitchen for the food shop, BackStore for another shop. Customer: order one product as pickup and one as delivery: the tablet rings (also on silent) until both are answered. Accept both, Assign a driver, press Ready: the customer sees Ready and the code; the driver sees the job. Hand over the pickup with a photo and the code: a wrong code is refused. No price shows except the cash to collect on the pickup. Decline a New order: it moves to Declined (migration 0114). Turn the tablet to landscape: each list has its own column. Settings: Leave shop.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
''',
'''95. [ ] Home like Grab: Home (Thai dummy data): the services that have a live discount (for example Plumbing and Cleaning) show a small badge like -20% on the icon; services without one show none. Website, Promos: make a Hero promo with a picture and a Promo promo: on Home the picture comes first with the title and a round chevron under it and the text line, then the other promos as a sideways row of cards. Remove the Hero: the usual one-card carousel comes back. A Hero without a picture looks like a normal card.
98. [ ] Kitchen / BackStore (migration 0113 on TEST first; npm install; a tablet or Simulator build with bash scripts/dev-store-build.sh): Website, Categories: switch Restaurant on for a food category. Vendor app, Team: Invite shop staff with a second phone number. Tablet: sign in with it, tap Join shop: the title says Kitchen for the food shop, BackStore for another shop. Customer: order one product as pickup and one as delivery: the tablet rings (also on silent) until both are answered. Accept both, Assign a driver, press Ready: the customer sees Ready and the code; the driver sees the job. Hand over the pickup with a photo and the code: a wrong code is refused. No price shows except the cash to collect on the pickup. Decline a New order: it moves to Declined (migration 0114). Turn the tablet to landscape: each list has its own column; an empty list and Declined are folded into a strip, tapping a title opens or folds it, and a folded New opens when another order arrives. Settings: Leave shop.
97. [ ] Delivery fee and Options (migration 0112 on TEST first): Vendor app, Products, Edit product: Add option group Size (Pick one: Small, Large +20) and Extras (Pick several: Egg +10), Save. Account, Delivery fee: Fixed fee 40, Free delivery over 500, Save. Customer app, the shop: Choose options does not add before a Size is picked; Large and Egg shows the price with both; the same item with other choices is a second line; Deliver to me shows Delivery fee on its own line, pickup does not; over 500 it says Free delivery. After ordering, the order page lists the choices and the fee. Set By distance with a limit and a minimum: the customer must share the location, a far customer and a small order get a plain message. Website, Vendor rules: switch off Vendor may change delivery fee: the vendor app shows Set by your franchise.
''')

p.replace_once('packages/types/src/store.test.ts',
'''import { orderStatusText, toOrderView, OrderRowSchema } from './orderView';
import { minutesSince, storeListOf, StoreBoardRowSchema, toStoreBoard } from './store';
import { showsCodeAtCounter } from './trust';
''',
'''import { orderStatusText, toOrderView, OrderRowSchema } from './orderView';
import { isListOpen, minutesSince, storeListOf, StoreBoardRowSchema, toStoreBoard } from './store';
import { showsCodeAtCounter } from './trust';
''')

p.replace_once('packages/types/src/store.test.ts',
'''    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
  });
''',
'''    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
  });

  it('a list is open while it has orders; Declined is closed until tapped; a tap wins until something changes', () => {
    expect([isListOpen('new', []), isListOpen('new', ['a']), isListOpen('declined', []), isListOpen('declined', ['a'])]).toEqual([false, true, false, false]);
    const closed = { open: false, ids: ['a', 'b'] };
    expect(isListOpen('new', ['a', 'b'], closed)).toBe(false);
    expect(isListOpen('new', ['b'], closed)).toBe(false); // one left the list
    expect(isListOpen('new', ['b', 'c'], closed)).toBe(true); // another order arrived, also when the number stays the same
    expect(isListOpen('ready', [], { open: true, ids: [] })).toBe(true); // an empty list opened by hand
    expect(isListOpen('ready', ['a'], { open: false, ids: [] })).toBe(true); // closed while empty, then an order came
    expect(isListOpen('ready', [], { open: true, ids: ['a'] })).toBe(false); // it became empty
    expect(isListOpen('declined', ['a', 'b'], { open: true, ids: ['a'] })).toBe(true);
    expect(isListOpen('declined', ['a', 'b'], { open: false, ids: ['a'] })).toBe(false); // a declined order never opens it
  });
''')

p.replace_once('packages/types/src/store.ts',
'''
/** Whole minutes since a moment, never below zero (the tablet's clock may be behind). */
''',
'''
/** What the person at the tablet chose for one list (tapping its title), and the orders that were in it at that moment. */
export type ListTap = { open: boolean; ids: readonly string[] };
/** Is a list open? By itself a list with orders is open, an empty one is closed, and Declined is always closed. A tap wins until the list
 * becomes empty or stops being empty; a list closed by hand also opens again when another order arrives in it, so nobody misses it. */
export const isListOpen = (list: StoreList, ids: readonly string[], tap?: ListTap): boolean => {
  const byItself = list !== 'declined' && ids.length > 0;
  if (!tap || (tap.ids.length === 0) !== (ids.length === 0)) return byItself;
  if (tap.open || list === 'declined') return tap.open;
  return ids.some((id) => !tap.ids.includes(id));
};

/** Whole minutes since a moment, never below zero (the tablet's clock may be behind). */
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore: new list Declined (migration 0114, patch 315, not yet applied to TEST): the orders the shop declined while they were New, for 24 hours, read only.
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: tap a list's title to fold it into a narrow strip or open it. Empty lists fold by themselves, Declined is always folded; a folded list opens when another order arrives in it (patch 316).
  2026-12-31  Kitchen / BackStore: new list Declined (migration 0114, patch 315, not yet applied to TEST): the orders the shop declined while they were New, for 24 hours, read only.
''')

p.apply()
