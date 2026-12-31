import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { sortOrdersForInbox, type DriverInfoView } from '@lelelolo/types';
import { Button, Card, EmptyState, OrderListItem, confirmAction } from '@lelelolo/ui';
import { useApis, useOrders } from '../state/AuthProvider';

/** The jobs of a driver on a Team. Only the orders the shop Assigned to them appear here (the database shows a driver nothing else). */
export const Jobs = ({ team, onLeft }: { team: DriverInfoView; onLeft: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const router = useRouter();
  const { orders, error: loadError, reload } = useOrders();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const shop = team.shopName.trim() === '' ? t('team.thisShop') : team.shopName;
  const leave = async () => {
    if (!apis) return;
    if (!(await confirmAction(t('driver.leaveTitle'), t('driver.leaveBody', { shop }), t('driver.leave')))) return;
    setBusy(true); setError(null);
    const r = await apis.team.leave();
    setBusy(false);
    if (r.ok) await onLeft(); else setError(r.message);
  };
  return (
    <>
      <Card><Text style={{ ...nativeText.body }}>{t('driver.worksFor', { shop })}</Text></Card>
      {loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{loadError}</Text> : null}
      {orders !== null && orders.length === 0 ? <EmptyState title={t('driver.noJobs')} help={t('driver.noJobsHelp', { shop })} /> : null}
      <View style={{ gap: spacing.md }}>
        {orders ? sortOrdersForInbox(orders).map((o) => (
          <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
        )) : null}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <Button label={t('driver.leave')} variant="secondary" disabled={busy} onPress={() => { void leave(); }} />
    </>
  );
};
