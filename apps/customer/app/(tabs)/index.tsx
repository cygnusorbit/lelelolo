import { useFocusEffect, useRouter } from 'expo-router';
import { setStatusBarStyle } from 'expo-status-bar';
import { useCallback } from 'react';
import { ScrollView, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, luminance, spacing } from '@lelelolo/tokens';
import { CUSTOMER_WIDGETS, visibleWidgets } from '@lelelolo/types';
import { FloatingButton, HeaderButton, HomeHeader, HomeSheet, SearchBar } from '@lelelolo/ui';
import { CustomerWidgetView, useHomeData } from '../../src/home/CustomerWidgets';
import { useHomeWidgets } from '../../src/state/session';

/** Home (Grab, IMG_5757): a slim coloured header (Scan, search, Rewards, Account), then the widgets the admin switched on, in the admin's order. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const widgets = visibleWidgets(useHomeWidgets('customer'), CUSTOMER_WIDGETS);
  const data = useHomeData();
  useFocusEffect(useCallback(() => {
    setStatusBarStyle(luminance(colors.primary) < 0.5 ? 'light' : 'dark');
    return () => setStatusBarStyle('auto');
  }, []));
  return (
    <View style={{ flex: 1 }}>
    <ScrollView style={{ flex: 1, backgroundColor: colors.primary }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>
      <HomeHeader>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
          <HeaderButton icon="scan-outline" label={t('scan.title')} onPress={() => router.push('/scan')} />
          <View style={{ flex: 1 }}>
            <SearchBar placeholder={t('home.search')} onPress={() => router.push('/search')} />
          </View>
          <HeaderButton icon="gift-outline" label={t('tab.rewards')} onPress={() => router.push('/rewards')} />
          <HeaderButton icon="person-circle-outline" label={t('tab.account')} onPress={() => router.push('/account')} />
        </View>
      </HomeHeader>
      <HomeSheet flat>
        {widgets.map((w) => <CustomerWidgetView key={w} kind={w} data={data} />)}
      </HomeSheet>
    </ScrollView>
    {widgets.includes('request_now') ? <FloatingButton icon="flash" label={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} /> : null}
    </View>
  );
}
