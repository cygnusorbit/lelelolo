"""Grab parity E4 order detail, E5 shop page, E6 Account, E7 Favourites.
Followed: MASTER_PLAN Interface rule (Layout follows Grab) and the Names table. Names added 2026-12-16 under the user's instruction 'Do E2 - E8, no questions': General, Support, Booking ID, Share with others."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch, ROOT

p = Patch("197_order-shop-account-fav")

# ---- E4 order detail: Booking ID with a share button (Grab shows it with a copy button; no clipboard package is installed, the phone share sheet has Copy)
O = "packages/ui/src/OrderViews.tsx"
p.replace_once(O, "  extraActions?: (extra: ExtraView) => ReactNode;\n};", "  extraActions?: (extra: ExtraView) => ReactNode;\n  /** Share the Booking ID (the share sheet has Copy). */\n  onShareId?: () => void;\n};", done_if="onShareId?: () => void;")
p.replace_once(O, "export const OrderDetailView = ({ order, items, extras, extraActions }: OrderDetailViewProps) => (", "export const OrderDetailView = ({ order, items, extras, extraActions, onShareId }: OrderDetailViewProps) => (", done_if="extraActions, onShareId }")
p.replace_once(O, "      <Muted>{translate('order.payWith', { method: paymentLabel[order.paymentMethod] })}</Muted>\n    </Card>",
"      <Muted>{translate('order.payWith', { method: paymentLabel[order.paymentMethod] })}</Muted>\n      <Muted>{translate('order.bookingId', { id: bookingId(order.id) })}</Muted>\n      {onShareId ? <Button label={translate('order.shareId')} variant=\"secondary\" onPress={onShareId} /> : null}\n    </Card>", done_if="order.bookingId")
p.replace_once(O, "import { Card } from './Card';", "import { Button } from './Button';\nimport { Card } from './Card';", done_if="import { Button } from './Button';")
p.replace_once(O, "const extraStatusLabel =", "/** The short Booking ID shown to people: the first 8 characters of the order id, upper case. */\nexport const bookingId = (orderId: string): string => orderId.replace(/-/g, '').slice(0, 8).toUpperCase();\n\nconst extraStatusLabel =", done_if="export const bookingId")
OD = "apps/customer/app/orders/[id].tsx"
p.replace_once(OD, "        order={order} items={detail.items} extras={detail.extras}\n", "        order={order} items={detail.items} extras={detail.extras}\n        onShareId={() => { void Share.share({ message: bookingId(order.id) }).catch(() => undefined); }}\n", done_if="onShareId=")
p.replace_once(OD, "import { Text, View } from 'react-native';", "import { Share, Text, View } from 'react-native';", done_if="import { Share, Text, View }")
p.replace_once(OD, "import { Button, Card, OrderDetailView,", "import { Button, Card, OrderDetailView, bookingId,", done_if="OrderDetailView, bookingId,")

# ---- E5 shop page: a More chip opens "Here's what you can do" (Share with others, Follow this shop)
S = "apps/customer/app/order/[vendorId].tsx"
p.replace_once(S, "import { Image, Text, View } from 'react-native';", "import { Image, Modal, Share, Text, View } from 'react-native';", done_if="Image, Modal, Share")
p.replace_once(S, "pickDisclaimer, readableOn,", "customerAppShopUrl, pickDisclaimer, readableOn,", done_if="customerAppShopUrl, pickDisclaimer")
p.replace_once(S, "import { Button, Card, Chip, Screen,", "import { BottomSheet, Button, Card, Chip, Screen,", done_if="import { BottomSheet, Button")
p.replace_once(S, "  const [following, setFollowing] = useState(false);\n", "  const [following, setFollowing] = useState(false);\n  const [optionsOpen, setOptionsOpen] = useState(false);\n", done_if="optionsOpen, setOptionsOpen")
p.replace_once(S, "          <ToggleSwitch label={t('shop.favourite')} value={following} onValueChange={(v) => { void follow(v); }} />\n",
"          <View style={{ flexDirection: 'row', gap: spacing.sm }}>\n            <Chip label={t('shop.share')} onPress={() => { void shareShop(); }} />\n            <Chip label={t('shop.more')} onPress={() => setOptionsOpen(true)} />\n          </View>\n", done_if="shop.more")
p.replace_once(S, "  const place = async () => {", "  const shareShop = async () => {\n    if (!isUuid(vendorId)) return;\n    try { await Share.share({ message: customerAppShopUrl(vendorId) }); } catch { setError(t('err.generic')); }\n  };\n\n  const place = async () => {", done_if="const shareShop")
p.replace_once(S, "      <VendorReviews vendorId={vendorId} />\n    </Screen>", """      <VendorReviews vendorId={vendorId} />
      <Modal visible={optionsOpen} transparent animationType="slide" onRequestClose={() => setOptionsOpen(false)}>
        <BottomSheet title={t('shop.options')} closeLabel={t('common.cancel')} onClose={() => setOptionsOpen(false)}>
          <View style={{ padding: spacing.lg, gap: spacing.md }}>
            <Button label={t('shop.shareOthers')} variant="secondary" onPress={() => { void shareShop(); }} />
            {status === 'signed_in' ? <ToggleSwitch label={t('shop.favourite')} value={following} onValueChange={(v) => { void follow(v); }} /> : null}
          </View>
        </BottomSheet>
      </Modal>
    </Screen>""", done_if="BottomSheet title={t('shop.options')}")

# ---- E6 Account like Grab: General, Support, then our own group; Rewards shows the Coins
A = "apps/customer/app/(tabs)/account.tsx"
p.replace_once(A, "import { BetaNote, BrandBadge, EmptyState, MenuGroup, MenuRow, ProfileHeader, Screen, SignOutButton } from '@lelelolo/ui';", "import { BetaNote, BrandBadge, EmptyState, MenuGroup, MenuRow, ProfileHeader, Screen, SectionHeader, SignOutButton } from '@lelelolo/ui';", done_if="ProfileHeader, Screen, SectionHeader")
p.replace_once(A, "  const [brand, setBrand] =", "  const [coins, setCoins] = useState<number | null>(null);\n  const [brand, setBrand] =", done_if="setCoins] = useState")
p.replace_once(A, "    void apis.account.brand().then((r) => { if (alive && r.ok) setBrand(r.data); });\n", "    void apis.account.brand().then((r) => { if (alive && r.ok) setBrand(r.data); });\n    void apis.rewards.progress().then((r) => { if (alive && r.ok) setCoins(r.data.coins); });\n", done_if="setCoins(r.data.coins)")

src = (ROOT / A).read_text(encoding="utf-8")
a = src.index("      <MenuGroup>\n        <MenuRow icon=\"heart-outline\"")
b = src.index("      <SignOutButton onSignOut={signOut} />")
old_block = src[a:b]
new_block = """      <SectionHeader title={t('acct.general')} />
      <MenuGroup>
        <MenuRow icon="heart-outline" label={t('fav.title')} onPress={() => router.push('/favourites')} />
        <MenuRow icon="location-outline" label={t('place.title')} detail={t('place.detail')} onPress={() => router.push('/places')} />
        <MenuRow icon="card-outline" label={t('acct.payment')} detail={profile?.preferredPayment ? paymentLabel[profile.preferredPayment] : t('acct.noPreference')} onPress={() => router.push('/edit-profile')} />
        <MenuRow icon="settings-outline" label={t('plat.settings')} detail={t('account.settingsDetail')} onPress={() => router.push('/settings')} />
        <MenuRow icon="shield-checkmark-outline" label={t('safety.title')} onPress={() => router.push('/safety')} />
        <MenuRow icon="globe-outline" label={t('plat.language')} detail={languageName(locale)} onPress={() => router.push('/language')} />
      </MenuGroup>
      <SectionHeader title={t('acct.support')} />
      <MenuGroup>
        <MenuRow icon="help-circle-outline" label={t('help.title')} onPress={() => router.push('/help')} />
      </MenuGroup>
      <SectionHeader title={t('account.more')} />
      <MenuGroup>
        <MenuRow icon="gift-outline" label={t('rewards.title')} detail={coins === null ? undefined : t('rewards.coins', { n: coins })} onPress={() => router.push('/rewards')} />
        <MenuRow icon="flash-outline" label={t('orders.myRequests')} onPress={() => router.push('/requests')} />
        <MenuRow icon="notifications-outline" label={t('plat.notifications')} badge={unread} onPress={() => router.push('/notifications')} />
        <MenuRow icon="scan-outline" label={t('scan.title')} detail={t('scan.detail')} onPress={() => router.push('/scan')} />
        <MenuRow icon="notifications-outline" label={t('palert.title')} onPress={() => router.push('/place-alerts')} />
        <MenuRow icon="people-outline" label={t('aff.title')} onPress={() => router.push('/affiliate')} />
      </MenuGroup>
"""
p.replace_once(A, old_block, new_block, done_if="acct.general")

# ---- E7 Favourites grouped by service, each group with the round arrow to Look Around for that service
F = "apps/customer/app/favourites.tsx"
p.replace_once(F, "import { EmptyState, MenuGroup, MenuRow, Screen } from '@lelelolo/ui';", "import { EmptyState, MenuGroup, MenuRow, Screen, SectionHeader } from '@lelelolo/ui';", done_if="Screen, SectionHeader }")
LISTED = "  const listed = (ids ?? []).flatMap((f) => { const v = shops.get(f.vendorId); return v ? [{ ...f, shop: v }] : []; });\n"
p.replace_once(F, LISTED,
"""  const listed = (ids ?? []).flatMap((f) => { const v = shops.get(f.vendorId); return v ? [{ ...f, shop: v }] : []; });
  // One group per service (Category), in the order the services first appear.
  const groups = listed.reduce<{ categoryId: string; rows: typeof listed }[]>((acc, f) => {
    const g = acc.find((x) => x.categoryId === f.shop.categoryId);
    if (g) g.rows.push(f); else acc.push({ categoryId: f.shop.categoryId, rows: [f] });
    return acc;
  }, []);
""", done_if="One group per service")
a2 = (ROOT / F).read_text(encoding="utf-8")
x = a2.index("      {listed.length > 0 ? (")
y = a2.index("    </Screen>")
p.replace_once(F, a2[x:y], """      {groups.map((g) => {
        const category = names.get(g.categoryId) ?? '';
        return (
          <View key={g.categoryId} style={{ gap: spacing.sm }}>
            <SectionHeader title={category} actionLabel={t('home.seeAll')} onAction={() => router.push({ pathname: '/look-around', params: { category: g.categoryId } })} />
            <MenuGroup>
              {g.rows.map((f) => (
                <MenuRow
                  key={f.vendorId}
                  icon={categoryIcon(category)}
                  label={f.shop.name}
                  detail={f.alerts.online || f.alerts.offer || f.alerts.coupon ? t('fav.notifyOn') : undefined}
                  onPress={() => router.push({ pathname: '/order/[vendorId]', params: { vendorId: f.vendorId, name: f.shop.name } })}
                />
              ))}
            </MenuGroup>
          </View>
        );
      })}
""", done_if="One group per service" and "groups.map")
p.replace_once(F, "import { Text } from 'react-native';", "import { Text, View } from 'react-native';", done_if="import { Text, View }")
p.replace_once(F, "import { nativeText } from '@lelelolo/tokens';", "import { nativeText, spacing } from '@lelelolo/tokens';", done_if="nativeText, spacing }")

# ---- i18n
EN = "packages/i18n/src/messages/en.ts"; TH = "packages/i18n/src/messages/th.ts"
p.replace_once(EN, "  'order.total': ", "  'order.bookingId': 'Booking ID: {{id}}',\n  'order.shareId': 'Share Booking ID',\n  'order.total': ".replace("\\n","\n"), done_if="'order.bookingId'")
p.replace_once(TH, "  'order.total': ", "  'order.bookingId': 'รหัสการจอง: {{id}}',\n  'order.shareId': 'แชร์รหัสการจอง',\n  'order.total': ".replace("\\n","\n"), done_if="'order.bookingId'")
p.replace_once(EN, "  'shop.favourite': ", "  'shop.share': 'Share',\n  'shop.more': 'More',\n  'shop.options': \"Here's what you can do\",\n  'shop.shareOthers': 'Share with others',\n  'acct.general': 'General',\n  'acct.support': 'Support',\n  'shop.favourite': ".replace("\\n","\n"), done_if="'shop.share'")
p.replace_once(TH, "  'shop.favourite': ", "  'shop.share': 'แชร์',\n  'shop.more': 'เพิ่มเติม',\n  'shop.options': 'คุณทำสิ่งนี้ได้',\n  'shop.shareOthers': 'แชร์ให้คนอื่น',\n  'acct.general': 'ทั่วไป',\n  'acct.support': 'ช่วยเหลือ',\n  'shop.favourite': ".replace("\\n","\n"), done_if="'shop.share'")
p.apply()
