import { useFocusEffect, useRouter } from 'expo-router';
import { setStatusBarStyle } from 'expo-status-bar';
import { useCallback } from 'react';
import { ScrollView, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, currentLook, luminance, spacing } from '@lelelolo/tokens';
import { CUSTOMER_WIDGETS, visibleWidgets } from '@lelelolo/types';
import { FloatingButton, HeaderButton, HomeHeader, HomeSheet, HomeStatusStrip, SearchBar } from '@lelelolo/ui';
import { CountryButton } from '../../src/home/CountryButton';
import { CustomerWidgetView, useHomeData } from '../../src/home/CustomerWidgets';
import { useHomeWidgets } from '../../src/state/session';

/** Home (Grab, IMG_5757): a coloured header (the Country button, then Scan, search, Rewards and Account; the admin can hide the three buttons), then the widgets the admin switched on, in the admin's order. */
export default function Home() {
  const t = useT();
  const router = useRouter();
  const widgets = visibleWidgets(useHomeWidgets('customer'), CUSTOMER_WIDGETS);
  const data = useHomeData();
  const look = currentLook();
  useFocusEffect(useCallback(() => {
    setStatusBarStyle(luminance(colors.header) < 0.5 ? 'light' : 'dark');
    return () => setStatusBarStyle('auto');
  }, []));
  return (
    <View style={{ flex: 1 }}>
    <ScrollView stickyHeaderIndices={[0]} style={{ flex: 1, backgroundColor: colors.header }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>
      <HomeStatusStrip />
      <HomeHeader>
        <CountryButton />
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
          {look.showScan ? <HeaderButton icon="scan-outline" label={t('scan.title')} onPress={() => router.push('/scan')} /> : null}
          <View style={{ flex: 1 }}>
            <SearchBar placeholder={t('home.search')} onPress={() => router.push('/search')} />
          </View>
          {look.showRewards ? <HeaderButton icon="gift-outline" label={t('tab.rewards')} onPress={() => router.push('/rewards')} /> : null}
          {look.showAccount ? <HeaderButton icon="person-circle-outline" label={t('tab.account')} onPress={() => router.push('/account')} /> : null}
        </View>
      </HomeHeader>
      <HomeSheet flat>
        {widgets.map((w) => <CustomerWidgetView key={w} kind={w} data={data} />)}
      </HomeSheet>
    </ScrollView>
    {widgets.includes('request_now') && look.showFloating ? <FloatingButton icon="flash" label={t('c.home.requestNow')} onPress={() => router.push(data.signedIn ? '/request/new' : '/sign-in')} /> : null}
    </View>
  );
}
