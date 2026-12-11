import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { EmptyState, MenuGroup, MenuRow, OrderListItem, Screen } from '@lelelolo/ui';
import { useCatalog } from '../../src/data/useCatalog';
import { useAuth, useOrders } from '../../src/state/session';

/** Activity tab: the customer's orders (newest and open first, titled by shop name) and a link to their Request now requests. */
export default function Activity() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const { orders, error, reload, configured } = useOrders();
  const { vendors } = useCatalog();
  const shopNames = useMemo(() => new Map(vendors.map((v) => [v.id, v.name])), [vendors]);
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const signedIn = configured && status === 'signed_in';

  return (
    <Screen scroll>
      {!configured ? <EmptyState title={t('orders.notConnected')} /> : null}
      {configured && status === 'signed_out' ? <EmptyState title={t('orders.signInToSee')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
      {signedIn ? (
        <MenuGroup>
          <MenuRow icon="flash-outline" label={t('orders.myRequests')} onPress={() => router.push('/requests')} />
        </MenuGroup>
      ) : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {signedIn && orders && orders.length === 0 ? <EmptyState title={t('orders.empty')} help={t('activity.emptyHelp')} actionLabel={t('activity.find')} onAction={() => router.push('/look-around')} /> : null}
      {signedIn && orders === null && !error ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('common.loading')}</Text> : null}
      <View style={{ gap: spacing.md }}>
        {signedIn && orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title={shopNames.get(o.vendorId) ?? t('orders.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
    </Screen>
  );
}
