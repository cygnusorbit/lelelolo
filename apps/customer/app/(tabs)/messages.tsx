import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { notificationTimeText } from '@lelelolo/types';
import { EmptyState, FloatingButton, InboxList, MenuGroup, Screen, ThreadRow } from '@lelelolo/ui';
import { useCountry } from '../../src/state/country';
import { useApis, useAuth, useInbox, useNotifications } from '../../src/state/session';

/** Messages tab (Grab IMG_5773): a big title, the pinned system threads (Latest updates, Offers), then every chat with a vendor, newest first, and a New chat button. */
export default function Messages() {
  const router = useRouter();
  const t = useT();
  const apis = useApis();
  const { status } = useAuth();
  const { visitorCountry } = useCountry();
  const { items, error, reload, configured } = useInbox();
  const notifications = useNotifications();
  const [offerCount, setOfferCount] = useState<number | null>(null);
  const [firstOffer, setFirstOffer] = useState<string | null>(null);
  useFocusEffect(useCallback(() => {
    void reload();
    if (!apis) return undefined;
    let alive = true;
    void apis.account.promos(visitorCountry).then((r) => { if (alive && r.ok) { setOfferCount(r.data.length); setFirstOffer(r.data[0]?.title ?? null); } });
    return () => { alive = false; };
  }, [reload, apis, visitorCountry]));
  const signedIn = configured && status === 'signed_in';
  const latest = notifications.items?.[0] ?? null;
  const unreadUpdates = notifications.items?.filter((n) => !n.read).length ?? 0;
  return (
    <View style={{ flex: 1 }}>
      <Screen safeTop scroll title={t('tab.messages')}>
        {!configured ? <EmptyState title={t('orders.notConnected')} /> : null}
        {configured ? (
          <MenuGroup indent={false}>
            {signedIn ? <ThreadRow icon="notifications-outline" title={t('msg.latestUpdates')} line={latest ? latest.title : t('plat.notif.empty')} time={latest ? notificationTimeText(latest.createdAtMs) : undefined} unread={unreadUpdates} onPress={() => router.push('/notifications')} /> : null}
            <ThreadRow icon="pricetag-outline" title={t('msg.offers')} line={firstOffer ?? t('offers.empty')} unread={0} onPress={() => router.push('/offers')} />
          </MenuGroup>
        ) : null}
        {configured && status === 'signed_out' ? <EmptyState title={t('msg.signIn')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
        {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
        {signedIn ? (
          <InboxList items={items} emptyTitle={t('msg.empty')} emptyHelp={t('msg.emptyHelpCustomer')} onOpen={(id) => router.push({ pathname: '/chat/[id]', params: { id } })} />
        ) : null}
      </Screen>
      {configured ? <FloatingButton icon="chatbubble-ellipses-outline" label={t('msg.newChat')} onPress={() => router.push('/look-around')} /> : null}
    </View>
  );
}
