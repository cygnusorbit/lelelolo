import { Tabs, useFocusEffect } from 'expo-router';
import { useCallback } from 'react';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, fontWeights, sizes } from '@lelelolo/tokens';
import { AppIcon, type IconName } from '@lelelolo/ui';
import { useAuth, useInbox } from '../../src/state/session';

const tabIcon = (on: IconName, off: IconName) => ({ focused, color }: { focused: boolean; color: string }) => <AppIcon name={focused ? on : off} size={sizes.tabIcon} color={color} />;

/** Grab-style bottom tabs: Home, Activity, Messages, Rewards, Account. Order and detail screens open on top (root Stack). */
export default function CustomerTabs() {
  const t = useT();
  const { status } = useAuth();
  const { items, reload } = useInbox();
  // Keep the unread count fresh: when the tabs come back into view (after a chat) and when the user switches tab.
  useFocusEffect(useCallback(() => { if (status === 'signed_in') void reload(); }, [status, reload]));
  const unread = status === 'signed_in' ? (items ?? []).reduce((n, i) => n + i.unread, 0) : 0;
  return (
    <Tabs
      screenListeners={{ focus: () => { if (status === 'signed_in') void reload(); } }}
      screenOptions={{
        tabBarActiveTintColor: colors.primaryInk,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: { backgroundColor: colors.background, borderTopColor: colors.border },
        tabBarLabelStyle: { fontSize: fontSizes.caption, fontWeight: fontWeights.semibold },
        tabBarBadgeStyle: { backgroundColor: colors.primaryInk, color: colors.onPrimaryInk, fontSize: fontSizes.caption },
        headerStyle: { backgroundColor: colors.background },
        headerTintColor: colors.text,
        headerTitleStyle: { fontWeight: fontWeights.bold },
        headerShadowVisible: false,
      }}
    >
      <Tabs.Screen name="index" options={{ title: t('tab.home'), headerShown: false, tabBarIcon: tabIcon('home', 'home-outline') }} />
      <Tabs.Screen name="activity" options={{ title: t('tab.activity'), tabBarIcon: tabIcon('receipt', 'receipt-outline') }} />
      <Tabs.Screen name="messages" options={{ title: t('tab.messages'), tabBarIcon: tabIcon('chatbubbles', 'chatbubbles-outline'), tabBarBadge: unread > 0 ? (unread > 99 ? '99+' : unread) : undefined }} />
      <Tabs.Screen name="rewards" options={{ title: t('tab.rewards'), tabBarIcon: tabIcon('gift', 'gift-outline') }} />
      <Tabs.Screen name="account" options={{ title: t('tab.account'), tabBarIcon: tabIcon('person-circle', 'person-circle-outline') }} />
    </Tabs>
  );
}
