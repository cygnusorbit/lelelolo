"""Patch 325 - Kitchen / BackStore: a big queue number on each order that is not Ready yet; plan, status and changelog. Asked for by the user 2026-12-31. Needs patch 324.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_325_queue_number.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('325_queue_number')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, sizes, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
''',
'''import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, scaledToText, sizes, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''
/** One order in one of the lists: number, way and waiting time on top, the items, then the buttons (under the items, or beside them on a wide card), with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, wide, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; wide: boolean; onChanged: () => Promise<void> }) => {
  const t = useT();
''',
'''
/** One order in one of the lists: booking number, way and waiting time on top with the big queue number at the right, the items, then the buttons (under the items, or beside them on a wide card), with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, wide, accent, soft, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; wide: boolean; accent: string; soft: string; onChanged: () => Promise<void> }) => {
  const t = useT();
''')

p.replace_once('apps/store/src/components/OrderCard.tsx',
'''    <View style={{ ...cardBoxStyle(), padding: 0, gap: 0, overflow: 'hidden' }}>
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
''',
'''    <View style={{ ...cardBoxStyle(), padding: 0, gap: 0, overflow: 'hidden' }}>
      <View style={{ ...line, borderBottomWidth: sizes.borderThin, flexDirection: 'row' }}>
        <View style={{ flex: 1, flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: spacing.md, rowGap: spacing.xs, padding: spacing.md }}>
          <H2 numberOfLines={1}>{bookingId(order.id)}</H2>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, paddingHorizontal: spacing.sm, paddingVertical: spacing.xs, borderRadius: radius.pill, backgroundColor: colors.primarySoft }}>
            <AppIcon name={pickup ? 'bag-handle-outline' : 'bicycle-outline'} color={colors.primaryInk} />
            <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t(pickup ? 'store.pickup' : 'store.delivery')}{order.list === 'on_my_way' ? ` · ${statusLabel[order.status]}` : ''}</Text>
          </View>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, marginLeft: 'auto' }}>
            <AppIcon name="time-outline" color={colors.textMuted} />
            <Muted>{time}</Muted>
          </View>
        </View>
        {order.queue === null ? null : (
          <View style={{ minWidth: wide ? sizes.cardPhoto : sizes.queueNumber, paddingHorizontal: spacing.sm, alignItems: 'center', justifyContent: 'center', backgroundColor: soft }}>
            <Text style={{ ...nativeText.h1, color: accent, fontSize: scaledToText(sizes.queueNumber), lineHeight: scaledToText(sizes.tile) }}>{order.queue}</Text>
          </View>
        )}
      </View>
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''    const perRow = Math.max(1, Math.min(orders.length, Math.floor((room + spacing.md) / (sizes.orderCard + spacing.md))));
    const cardWidth = Math.floor((room - spacing.md * (perRow - 1)) / perRow);
''',
'''    const perRow = Math.max(1, Math.min(orders.length, Math.floor((room + spacing.md) / (sizes.orderCard + spacing.md))));
    const { accent, soft } = listLook(list, board.kitchen);
    const cardWidth = Math.floor((room - spacing.md * (perRow - 1)) / perRow);
''')

p.replace_once('apps/store/src/components/OrderLists.tsx',
'''      <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', gap: spacing.md }}>
        {orders.map((o) => <View key={o.id} style={{ width: cardWidth }}><OrderCard order={o} drivers={board.drivers} nowMs={nowMs} wide={cardWidth >= sizes.orderCard * 2} onChanged={reload} /></View>)}
      </View>
''',
'''      <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', gap: spacing.md }}>
        {orders.map((o) => <View key={o.id} style={{ width: cardWidth }}><OrderCard order={o} drivers={board.drivers} nowMs={nowMs} wide={cardWidth >= sizes.orderCard * 2} accent={accent} soft={soft} onChanged={reload} /></View>)}
      </View>
''')

p.replace_once('docs/MASTER_PLAN.md',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it (the slide toggle **New order alarm**, top left, turns the sound and vibration off; opening the app again turns it back on); then Preparing, Ready, driver, On my way, done. Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; the open lists together always fill the width of the screen, and each list has its own icon and colour; by itself an empty list is folded, a list with orders is open, and Declined is always folded; the button **Close Empty Tab** beside Settings folds the empty lists that were opened by hand. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''',
'''- **Control levels: Master, then Franchise, then Vendor; the higher level wins.** The franchise can add vendors (Add vendor, Add many vendors); the vendor claims the shop with their own phone number, and franchise staff never use the vendor's login. **Vendor rules** (slide toggles and limits, for all vendors of a franchise with an exception per vendor): may add services and products, new items need approval, may change prices, lowest price and biggest discount, may change weekly hours, may create coupons. The database enforces them. Every change a franchise makes to a shop is recorded and the vendor is told. A price change never touches an order already placed. **Suspend** can only be lifted by the level that set it or a higher one.
- **Kitchen / BackStore:** one app, made for a tablet, that shows "Kitchen" for restaurants and "BackStore" for shops. A new order rings until someone accepts it (the slide toggle **New order alarm**, top left, turns the sound and vibration off; opening the app again turns it back on); then Preparing, Ready, driver, On my way, done. Each card in New and Preparing shows a big number, its place in the queue: 1 is the oldest order that is not Ready yet; when an order becomes Ready (or is declined or cancelled) the ones behind it move up (decided 2026-12-31 by the user). Drivers are arranged by Manual (staff pick a driver of the shop's Team) or Auto (offered to a Free driver, the one waiting longest first, then the next; staff are told when nobody accepts). A driver's live location is never used outside an active order (section 2). Shop staff sign in for one shop only. The code is apps/store. **Decided 2026-12-30 by the user:** inviting Shop staff is a Pro tool, like Team; Shop staff may decline an order only while it is New (after that only the vendor cancels); they see no prices, only the cash to collect on a pickup paid in cash. The app shows orders with products that go out by delivery or pickup; services at the customer's place stay in the vendor app. A pickup is handed over in this app with a proof photo and the customer's code (the customer sees the code when the order is Ready). A fifth list, **Declined**, keeps the orders the shop declined while they were New for 24 hours, and a tablet in landscape shows each list in its own column; a narrower screen shows one list at a time. Tapping a list's title folds its column into a narrow strip or opens it, with a short slide; the open lists together always fill the width of the screen, and each list has its own icon and colour; by itself an empty list is folded, a list with orders is open, and Declined is always folded; the button **Close Empty Tab** beside Settings folds the empty lists that were opened by hand. A list folded by hand opens again when another order arrives in it, so nobody misses one (all decided 2026-12-31 by the user, except this last safety rule, added while building).

''')

p.replace_once('docs/STATUS.md',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list, a tint per list (321), the slide toggle New order alarm (322), the button Close Empty Tab (323). Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''',
'''## Current position
- Kitchen / BackStore, Declined (2026-12-31, patch 315, migration 0114 applied to TEST 2026-12-31: both functions match the file, and a rolled-back trial of a decline and a customer's cancellation passed): a fifth list with the orders the shop declined while New, for 24 hours; one column per list on a tablet in landscape. The columns fold with a slide (patches 316 and 317): empty lists and Declined by themselves, any list by tapping its title. New look (patch 319): open lists fill the width, lines, icons and colours per list, a tint per list (321), the slide toggle New order alarm (322), the button Close Empty Tab (323), a big queue number per order (325). Seen on the iPad Simulator against TEST: sign-in, the titles Kitchen and BackStore, New, Accept, Decline, Preparing, landscape columns, Settings, Sign out, and a whole pickup (Ready, photo, wrong code refused, right code, done). Not yet seen there: the ring by ear, Assign. Known: after a wrong code the uploaded photo stays in storage as an unused file (no delete rule on order-photos).
- Kitchen / BackStore with Manual (2026-12-30, patch 310, migration 0113 applied to TEST 2026-12-30: all 21 functions match the file, and a rolled-back trial of invite, join, order, accept, Ready, wrong code, hand over and leave passed): new app apps/store for tablets, "Kitchen" when the Master switches Restaurant on for the category, else "BackStore". Lists New, Preparing, Ready, On my way; rings (sound and vibration) while an order is New; Accept, Decline, Ready, Assign a Team driver, hand over a pickup with a proof photo and the customer's code. Shop staff: the vendor invites a phone number on the Team screen (Pro), the person taps Join shop. Shop staff cannot read the orders table: store_board() gives them the lists without prices or customer data. Checked in a browser against a local database with one restaurant and one shop; not on a tablet. Known limits: the lists refresh every 5 seconds (no live channel); with the app closed only a push message tells the tablet, and push is not set up for this app yet (no Expo project id, no Apple/Firebase set-up); cash collected by Shop staff is still marked as received by the vendor in the vendor app; the franchise and the Master cannot see a shop's Shop staff yet (belongs to Franchise control).
''')

p.replace_once('packages/tokens/src/index.ts',
'''  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, button: 56, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128, orderColumn: 200, orderCard: 280,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
''',
'''  tabIcon: 24, icon: 20, tile: 56, tileIcon: 26, serviceIcon: 40, railCard: 220, badge: 20, searchBar: 40, button: 56, buttonSmall: 32, chip: 36, listRow: 52, rowIcon: 36, phonePreview: 280, mapPoint: 24,
  avatarSmall: 64, cardPhoto: 96, promoCard: 132, heroBanner: 160, sosButton: 128, orderColumn: 200, orderCard: 280, queueNumber: 44,
  /** Widest a website page or dialog grows: sign-in form, narrow page, wide page, dialog. */
''')

p.replace_once('packages/types/src/store.test.ts',
'''    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
  });
''',
'''    expect([at('accepted', true, 'pickup'), at('started', true, 'pickup')]).toEqual(['ready', 'ready']);
  });

  it('numbers the orders that are not Ready yet, oldest first, and closes the gap when one is Ready', () => {
    const order = (n: number, minute: number, over: Record<string, unknown> = {}) => ({ id: id.slice(0, -1) + n, status: 'accepted', created_at: `2026-12-30T10:0${minute}:00Z`, ready_at: null, fulfilment: 'pickup', driver_id: null, collect_minor: null, currency: 'THB', items: [], ...over });
    const queue = (orders: unknown[]) => toStoreBoard(StoreBoardRowSchema.parse({ shop_name: 'Noodle House', kitchen: true, is_vendor: false, drivers: [], orders }))!.orders.map((o) => [Number(o.id.slice(-1)), o.queue]);
    expect(queue([order(3, 5, { status: 'requested' }), order(1, 1), order(2, 2)])).toEqual([[1, 1], [2, 2], [3, 3]]);
    expect(queue([order(1, 1, { ready_at: '2026-12-30T10:09:00Z' }), order(2, 2), order(3, 5, { status: 'requested' })])).toEqual([[1, null], [2, 1], [3, 2]]);
    expect(queue([order(1, 1, { status: 'cancelled', declined_at: '2026-12-30T10:09:00Z' }), order(2, 2, { status: 'on_the_way', fulfilment: 'delivery' }), order(3, 5)])).toEqual([[1, null], [2, null], [3, 1]]);
    expect(queue([order(2, 1), order(1, 1)])).toEqual(queue([order(1, 1), order(2, 1)])); // placed at the same moment: always the same order
  });
''')

p.replace_once('packages/types/src/store.ts',
'''  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number; declinedAtMs: number | null;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
''',
'''  id: string; status: OrderStatus; list: StoreList; fulfilment: Fulfilment; createdAtMs: number; declinedAtMs: number | null;
  /** Place in the queue: 1 is the oldest order that is not Ready yet. Null once it is Ready, on its way or declined. */
  queue: number | null;
  driverId: string | null; collectMinor: number | null; currency: string; items: StoreItemView[];
''')

p.replace_once('packages/types/src/store.ts',
'''
export const toStoreBoard = (row: z.infer<typeof StoreBoardRowSchema>): StoreBoardView | null => (row === null ? null : {
''',
'''
/** Oldest first; two orders of the same moment keep one fixed order, so they never swap places on the screen. Then every order still to be made gets its number. */
const inQueue = (orders: readonly Omit<StoreOrderView, 'queue'>[]): StoreOrderView[] => {
  let last = 0;
  return [...orders]
    .sort((a, b) => a.createdAtMs - b.createdAtMs || (a.id < b.id ? -1 : 1))
    .map((o) => ({ ...o, queue: o.list === 'new' || o.list === 'preparing' ? (last += 1) : null }));
};

export const toStoreBoard = (row: z.infer<typeof StoreBoardRowSchema>): StoreBoardView | null => (row === null ? null : {
''')

p.replace_once('packages/types/src/store.ts',
'''  drivers: row.drivers.map((d) => ({ driverId: d.driver_id, name: d.name, phone: d.phone, openJobs: d.open_jobs })),
  orders: row.orders.map((o) => ({
    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
''',
'''  drivers: row.drivers.map((d) => ({ driverId: d.driver_id, name: d.name, phone: d.phone, openJobs: d.open_jobs })),
  orders: inQueue(row.orders.map((o) => ({
    id: o.id, status: o.status, list: storeListOf({ status: o.status, ready: o.ready_at !== null, fulfilment: o.fulfilment }), fulfilment: o.fulfilment,
''')

p.replace_once('packages/types/src/store.ts',
'''    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
  })),
});
''',
'''    items: o.items.map((i) => ({ title: i.title, quantity: i.quantity, choices: i.choices.join(', ') })),
  }))),
});
''')

p.replace_once('readme.txt',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
''',
'''  == Unreleased (goes into the next major push) ==
  2026-12-31  Kitchen / BackStore: a big number on each New and Preparing order shows its place in the queue; it moves up when an order before it is Ready. Orders placed at the same moment no longer swap places (patch 325).
  2026-12-31  Kitchen / BackStore in landscape: button Close Empty Tab beside Settings folds the empty lists that were opened by hand (patches 323 and 324).
''')

p.apply()
