import { Tabs, useFocusEffect } from 'expo-router';
import { useCallback } from 'react';
import { useT } from '@lelelolo/i18n';
import { colors, currentLook, fontOnly, navTitleStyle, sizes, nativeText } from '@lelelolo/tokens';
import { AppIcon, type IconName } from '@lelelolo/ui';
import { useAuth, useInbox } from '../../src/state/AuthProvider';
import { useIsDriver } from '../../src/state/isDriver';

const tabIcon = (on: IconName, off: IconName) => ({ focused, color }: { focused: boolean; color: string }) => <AppIcon name={focused || currentLook().tabIcons === 'filled' ? on : off} size={sizes.tabIcon} color={color} />;

/** Vendor app tabs (Grab driver style): Home with the online switch, Jobs (requests nearby), Orders, Messages, Account. */
export default function VendorTabs() {
  const t = useT();
  const { status } = useAuth();
  const { items, reload } = useInbox();
  const isDriver = useIsDriver() === true; // a driver works in the Driver app; here only Home (which says so) and Account are left
  // Keep the unread count fresh: when the tabs come back into view (after a chat) and when the vendor switches tab.
  useFocusEffect(useCallback(() => { if (status === 'signed_in') void reload(); }, [status, reload]));
  const unread = status === 'signed_in' ? (items ?? []).reduce((n, i) => n + i.unread, 0) : 0;
  return (
    <Tabs
      screenListeners={{ focus: () => { if (status === 'signed_in') void reload(); } }}
      screenOptions={{
        tabBarActiveTintColor: colors.primaryInk,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: { backgroundColor: colors.background, borderTopColor: colors.border },
        tabBarLabelStyle: fontOnly('label'),
        tabBarBadgeStyle: { ...nativeText.caption, color: colors.onPrimaryInk, backgroundColor: colors.primaryInk },
        headerStyle: { backgroundColor: colors.background },
        headerTintColor: colors.text,
        headerTitleStyle: navTitleStyle(),
        headerShadowVisible: false,
      }}
    >
      <Tabs.Screen name="index" options={{ title: t('tab.home'), headerShown: false, tabBarIcon: tabIcon('home', 'home-outline') }} />
      <Tabs.Screen name="requests" options={{ href: isDriver ? null : undefined, title: t('tab.jobs'), headerTitle: t('vh.requests'), tabBarIcon: tabIcon('flash', 'flash-outline') }} />
      <Tabs.Screen name="orders" options={{ href: isDriver ? null : undefined, title: t('tab.orders'), tabBarIcon: tabIcon('receipt', 'receipt-outline') }} />
      <Tabs.Screen name="messages" options={{ href: isDriver ? null : undefined, title: t('tab.messages'), tabBarIcon: tabIcon('chatbubbles', 'chatbubbles-outline'), tabBarBadge: unread > 0 ? (unread > 99 ? '99+' : unread) : undefined }} />
      <Tabs.Screen name="account" options={{ title: t('tab.account'), tabBarIcon: tabIcon('person-circle', 'person-circle-outline') }} />
    </Tabs>
  );
}
