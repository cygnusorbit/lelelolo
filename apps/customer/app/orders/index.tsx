import { useRouter } from 'expo-router';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox } from '@lelelolo/types';
import { Button, LanguageToggle, OrderListItem, Screen, SignOutButton } from '@lelelolo/ui';
import { useSignOut } from '../../src/state/PushRegistration';
import { useAuth, useOrders } from '../../src/state/session';

export default function MyOrders() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const signOut = useSignOut();
  const { orders, error, reload, configured } = useOrders();

  return (
    <Screen scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('orders.notConnected')}</Text> : null}
      {configured && status === 'signed_out' ? <Button label={t('orders.signInToSee')} onPress={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {orders && orders.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('orders.empty')}</Text> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title={t('orders.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {configured && status === 'signed_in' ? <Button label={t('orders.myRequests')} variant="secondary" onPress={() => router.push('/requests')} /> : null}
      {configured && status === 'signed_in' ? <Button label={t('plat.notifications')} variant="secondary" onPress={() => router.push('/notifications')} /> : null}
      {configured && status === 'signed_in' ? <Button label={t('rewards.title')} variant="secondary" onPress={() => router.push('/rewards')} /> : null}
      {configured && status === 'signed_in' ? <Button label={t('plat.settings')} variant="secondary" onPress={() => router.push('/settings')} /> : null}
      <LanguageToggle />
      {status === 'signed_in' ? <SignOutButton onSignOut={signOut} /> : null}
      {configured ? <Button label={t('common.refresh')} variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
