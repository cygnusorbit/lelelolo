import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox, type DriverInfoView } from '@lelelolo/types';
import { Button, Card, EmptyState, OrderListItem, Screen, confirmAction } from '@lelelolo/ui';
import { useApis, useOrders } from '../state/AuthProvider';
import { refreshDriverMode } from '../state/driverMode';

/** Driver mode: what a person sees after joining a vendor's Team. Only the orders the vendor Assigned to them appear here (the database shows a driver nothing else). */
export const DriverHome = ({ info }: { info: DriverInfoView }) => {
  const t = useT();
  const apis = useApis();
  const router = useRouter();
  const { orders, error: loadError, reload } = useOrders();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const shop = info.shopName.trim() === '' ? t('team.thisShop') : info.shopName;
  const leave = async () => {
    if (!apis) return;
    if (!(await confirmAction(t('driver.leaveTitle'), t('driver.leaveBody', { shop }), t('driver.leave')))) return;
    setBusy(true); setError(null);
    const r = await apis.team.leave();
    setBusy(false);
    if (r.ok) await refreshDriverMode(apis.team); else setError(r.message);
  };
  return (
    <Screen scroll title={t('driver.title')}>
      <Card><Text style={{ ...nativeText.body }}>{t('driver.worksFor', { shop })}</Text></Card>
      {loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{loadError}</Text> : null}
      {orders !== null && orders.length === 0 ? <EmptyState title={t('driver.noJobs')} help={t('driver.noJobsHelp', { shop })} /> : null}
      {orders && orders.length > 0 ? (
        <View style={{ gap: spacing.md }}>
          <Text style={{ ...nativeText.h2 }}>{t('driver.jobs')}</Text>
          {sortOrdersForInbox(orders).map((o) => (
            <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
          ))}
        </View>
      ) : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={t('driver.leave')} variant="secondary" disabled={busy} onPress={() => { void leave(); }} />
    </Screen>
  );
};
