import { useFocusEffect, useRouter } from 'expo-router';
import { setStatusBarStyle } from 'expo-status-bar';
import { useCallback } from 'react';
import { ScrollView } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, luminance } from '@lelelolo/tokens';
import { CUSTOMER_WIDGETS, visibleWidgets } from '@lelelolo/types';
import { HomeHeader, HomeSheet, SearchBar } from '@lelelolo/ui';
import { CustomerWidgetView, useHomeData } from '../../src/home/CustomerWidgets';
import { greetingKey } from '../../src/home/greeting';
import { useHomeWidgets } from '../../src/state/session';

/** Home (Grab-style): coloured header with a greeting and search, then the widgets the admin switched on, in the admin's order. */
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
    <ScrollView style={{ flex: 1, backgroundColor: colors.primary }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>
      <HomeHeader greeting={t(greetingKey(new Date().getHours()))}>
        <SearchBar placeholder={t('home.search')} onPress={() => router.push('/look-around')} />
      </HomeHeader>
      <HomeSheet>
        {widgets.map((w) => <CustomerWidgetView key={w} kind={w} data={data} />)}
      </HomeSheet>
    </ScrollView>
  );
}
