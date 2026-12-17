"""Grab parity B (customer Home, Grab IMG_5758 and IMG_5759): Vendor feed in two columns, Notification prompt widget (new key, migration 0053), floating Request now button.
Followed: MASTER_PLAN Interface rule (home screen of widgets that admins switch on and order); section 19; Names: Notification prompt, Request now, Home widgets, Vendor.
Not built: the offer tag (no data source), the promo hero layout, badges on service pictures."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _patchlib import Patch

p = Patch("184_home-feed-prompt-fab")

# widget key everywhere it is listed
p.replace_once("packages/types/src/appearance.ts", "['wallet', 'services', 'promos', 'request_now',", "['wallet', 'services', 'promos', 'notification_prompt', 'request_now',", done_if="'promos', 'notification_prompt'")
p.replace_once("packages/db-tests/src/account.test.ts", "['wallet', 'services', 'promos', 'request_now', 'promo_invite',", "['wallet', 'services', 'promos', 'notification_prompt', 'request_now', 'promo_invite',", done_if="'promos', 'notification_prompt'")
WE = "apps/web/src/components/WidgetEditor.tsx"
p.replace_once(WE, "  services: { name: 'Service tiles', help: 'Two rows of category icons; tapping one opens the map on that service' },",
               "  services: { name: 'Service tiles', help: 'Two rows of five category icons, swipe sideways for more; tapping one opens the map on that service' },", done_if="swipe sideways for more")
p.replace_once(WE, "  request_now: { name: 'Request now', help: 'Card that starts an instant request' },",
               "  notification_prompt: { name: 'Notification prompt', help: 'Card with a Turn on button, shown to signed-in customers while phone notifications are off' },\n  request_now: { name: 'Request now', help: 'Two cards side by side (Request now and Look Around) and the round Request now button that floats above the tabs' },", done_if="notification_prompt: {")
p.replace_once(WE, "  nearby: { name: 'Near you', help: 'Sideways list of the closest vendors' },", "  nearby: { name: 'Near you', help: 'Two columns of the closest vendors' },", done_if="Two columns of the closest vendors")

# FloatingButton (shared)
H = "packages/ui/src/HomeViews.tsx"
p.replace_once(H, "/** A small round count (unread messages, notifications).",
"""/** The round button that floats at the bottom right of a home screen, above the tabs (Grab). The parent must fill the screen (flex 1). */
export const FloatingButton = ({ icon, label, onPress }: { icon: IconName; label: string; onPress: () => void }) => (
  <Pressable
    accessibilityRole="button"
    accessibilityLabel={label}
    onPress={onPress}
    style={({ pressed }) => ({ position: 'absolute', right: spacing.lg, bottom: spacing.lg, width: sizes.button, height: sizes.button, borderRadius: radius.pill, backgroundColor: colors.background, borderWidth: sizes.borderThin, borderColor: colors.border, alignItems: 'center', justifyContent: 'center', opacity: pressed ? 0.9 : 1 })}
  >
    <AppIcon name={icon} size={sizes.tileIcon} color={colors.primaryInk} />
  </Pressable>
);

/** A small round count (unread messages, notifications).""", done_if="export const FloatingButton")

# permission hook
P = "apps/customer/src/state/PushRegistration.tsx"
p.replace_once(P, "import { useCallback, useMemo } from 'react';\nimport { Platform } from 'react-native';\nimport { useRouter } from 'expo-router';",
               "import { useCallback, useMemo, useState } from 'react';\nimport { Linking, Platform } from 'react-native';\nimport { useFocusEffect, useRouter } from 'expo-router';", done_if="useFocusEffect, useRouter")
p.replace_once(P, "import { signOutEverywhere, signOutWithPush, usePushRegistration,", "import { registerForPush, signOutEverywhere, signOutWithPush, usePushRegistration,", done_if="import { registerForPush,")
p.replace_once(P, "/** Put once inside the sign-in provider.",
"""/**
 * The Notification prompt on Home: `show` is true for a signed-in person whose phone notifications are off. `turnOn` asks the phone for permission and saves the
 * push token; when the phone will not ask again it opens the app's page in the phone's Settings. A build without the notification module never shows the prompt.
 */
export const useNotificationPrompt = (): { show: boolean; turnOn: () => Promise<void> } => {
  const { client, userId } = useAuth();
  const { locale } = useLocale();
  const [granted, setGranted] = useState<boolean | null>(null);
  const refresh = useCallback(async () => {
    try {
      const Notifications = await import('expo-notifications');
      setGranted((await Notifications.getPermissionsAsync()).granted);
    } catch { setGranted(null); }
  }, []);
  useFocusEffect(useCallback(() => { void refresh(); }, [refresh]));
  const turnOn = useCallback(async () => {
    try {
      const Notifications = await import('expo-notifications');
      const asked = await Notifications.requestPermissionsAsync();
      if (asked.granted) {
        if (client) await registerForPush(client, 'customer', () => loadNativePush(locale));
      } else if (!asked.canAskAgain) {
        await Linking.openSettings();
      }
    } catch (error) {
      console.warn('[push] could not turn on notifications', error);
    }
    await refresh();
  }, [client, locale, refresh]);
  return { show: userId !== null && granted === false, turnOn };
};

/** Put once inside the sign-in provider.""", done_if="export const useNotificationPrompt")

# widgets
W = "apps/customer/src/home/CustomerWidgets.tsx"
p.replace_once(W, "import { Image, Pressable, ScrollView, Text, View } from 'react-native';", "import { Image, Pressable, Text, View } from 'react-native';", done_if="import { Image, Pressable, Text, View }")
p.replace_once(W, "import { useRouteByPosition } from '../state/useRouteByPosition';", "import { useNotificationPrompt } from '../state/PushRegistration';\nimport { useRouteByPosition } from '../state/useRouteByPosition';", done_if="useNotificationPrompt } from")
p.replace_once(W, "const NEARBY_COUNT = 8;", "const NEARBY_COUNT = 8; // two columns of four\nconst FEED_PHOTO_RATIO = 4 / 3;", done_if="FEED_PHOTO_RATIO = 4 / 3")
p.replace_once(W, """      style={({ pressed }) => ({ ...cardBoxStyle(), width: sizes.railCard, gap: spacing.xs, opacity: pressed ? 0.85 : 1 })}
    >
      {photoUrl ? (
        <Image accessibilityIgnoresInvertColors source={{ uri: photoUrl }} style={{ width: '100%', height: sizes.cardPhoto, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />
      ) : (
        <View style={{ width: '100%', height: sizes.cardPhoto, borderRadius: radius.md, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name={iconName} size={sizes.tileIcon} color={colors.primaryInk} />
        </View>
      )}
      <TranslatedText numberOfLines={1} style={{ ...nativeText.h3 }} text={vendor.name} />
      <Text numberOfLines={1} style={{ ...nativeText.caption }}>{categoryName} · {formatDistance(vendor.distanceM)}</Text>
      <Text numberOfLines={1} style={{ ...nativeText.caption, color: colors.text }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}</Text>
    </Pressable>""",
"""      style={({ pressed }) => ({ ...cardBoxStyle(), width: '48%', padding: spacing.sm, gap: spacing.xs, opacity: pressed ? 0.85 : 1 })}
    >
      {photoUrl ? (
        <Image accessibilityIgnoresInvertColors source={{ uri: photoUrl }} style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />
      ) : (
        <View style={{ width: '100%', aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <AppIcon name={iconName} size={sizes.serviceIcon} color={colors.primaryInk} />
        </View>
      )}
      <TranslatedText numberOfLines={2} style={{ ...nativeText.h3 }} text={vendor.name} />
      <Text numberOfLines={1} style={{ ...nativeText.body }}>{rating === null ? t('v.new') : `★ ${rating} (${vendor.reviewCount})`} · {formatPrice(vendor.minPriceMinor)}</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs }}>
        <AppIcon name={iconName} size={sizes.icon} color={colors.textMuted} />
        <Text numberOfLines={1} style={{ ...nativeText.caption, flex: 1 }}>{categoryName} · {formatDistance(vendor.distanceM)}</Text>
      </View>
    </Pressable>""", done_if="aspectRatio: FEED_PHOTO_RATIO, borderRadius: radius.md, backgroundColor: colors.primarySoft }} />")
p.replace_once(W, """        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md }} style={{ marginHorizontal: -spacing.lg }}>
          <View style={{ width: spacing.lg - spacing.md }} />
          {data.nearby.map((v) => <NearbyCard key={v.id} vendor={v} categoryName={data.categoryName(v.categoryId)} iconName={data.categoryIconName(v.categoryId)} photoUrl={v.photoPath ? data.photoUrl(v.photoPath) : null} onPress={() => data.openShop(v)} />)}
          <View style={{ width: spacing.lg - spacing.md }} />
        </ScrollView>""",
"""        <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: spacing.md }}>
          {data.nearby.map((v) => <NearbyCard key={v.id} vendor={v} categoryName={data.categoryName(v.categoryId)} iconName={data.categoryIconName(v.categoryId)} photoUrl={v.photoPath ? data.photoUrl(v.photoPath) : null} onPress={() => data.openShop(v)} />)}
        </View>""", done_if="justifyContent: 'space-between', rowGap: spacing.md }}>\n          {data.nearby")
p.replace_once(W, "const PromoInvite = () => {",
"""/** Shown to a signed-in customer while phone notifications are off (website: Home widgets, Notification prompt). */
const NotificationPrompt = () => {
  const t = useT();
  const { show, turnOn } = useNotificationPrompt();
  if (!show) return null;
  return <Banner icon="notifications-outline" title={t('home.notify.title')} body={t('home.notify.body')} actionLabel={t('home.notify.action')} onPress={() => { void turnOn(); }} />;
};

const PromoInvite = () => {""", done_if="const NotificationPrompt")
p.replace_once(W, "    case 'request_now': return <RequestNow data={data} />;", "    case 'notification_prompt': return <NotificationPrompt />;\n    case 'request_now': return <RequestNow data={data} />;", done_if="case 'notification_prompt'")

# Home screen: floating button
I = "apps/customer/app/(tabs)/index.tsx"
p.replace_once(I, "import { HeaderButton, HomeHeader, HomeSheet, SearchBar }", "import { FloatingButton, HeaderButton, HomeHeader, HomeSheet, SearchBar }", done_if="FloatingButton, HeaderButton")
p.replace_once(I, """  return (
    <ScrollView style={{ flex: 1, backgroundColor: colors.primary }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>
      <HomeHeader>""", """  return (
    <View style={{ flex: 1 }}>
    <ScrollView style={{ flex: 1, backgroundColor: colors.primary }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>
      <HomeHeader>""", done_if="    <View style={{ flex: 1 }}>\n    <ScrollView")
p.replace_once(I, """      </HomeSheet>
    </ScrollView>
  );""", """      </HomeSheet>
    </ScrollView>
    {widgets.includes('request_now') ? <FloatingButton icon="flash" label={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} /> : null}
    </View>
  );""", done_if="<FloatingButton icon=\"flash\"")

# i18n
EN = "packages/i18n/src/messages/en.ts"
TH = "packages/i18n/src/messages/th.ts"
p.replace_once(EN, "  'home.lookAround.line': 'See vendors on the map',\n", "  'home.lookAround.line': 'See vendors on the map',\n  'home.notify.title': 'Turn on notifications and get timely updates',\n  'home.notify.body': 'Hear when a vendor answers your request, is on the way or has a new offer.',\n  'home.notify.action': 'Turn on',\n", done_if="'home.notify.title'")
p.replace_once(TH, "  'home.lookAround.line': 'ดูผู้ให้บริการบนแผนที่',\n", "  'home.lookAround.line': 'ดูผู้ให้บริการบนแผนที่',\n  'home.notify.title': 'เปิดการแจ้งเตือนเพื่อรับข่าวสารทันเวลา',\n  'home.notify.body': 'รู้ทันทีเมื่อผู้ให้บริการตอบรับคำขอ กำลังเดินทางมา หรือมีข้อเสนอใหม่',\n  'home.notify.action': 'เปิด',\n", done_if="'home.notify.title'")
# the in-process test database loads migrations one by one
p.replace_once("packages/db-tests/src/harness.ts", "  await db.exec(migration('0052_driver_sos.sql'));\n", "  await db.exec(migration('0052_driver_sos.sql'));\n  await db.exec(migration('0053_home_notification_prompt.sql'));\n", done_if="0053_home_notification_prompt")
p.apply()
