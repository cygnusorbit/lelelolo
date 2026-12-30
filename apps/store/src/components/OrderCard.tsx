import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { bookingId, Button, Card, confirmAction, H2, H3, Muted } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { AssignSheet } from './AssignSheet';
import { HandOver } from './HandOver';

/** One order in one of the lists, with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; onChanged: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [assigning, setAssigning] = useState(false);
  if (!apis) return null;
  const run = async (job: Promise<ApiResult<null>>) => {
    setBusy(true); setError(null);
    const r = await job;
    if (!r.ok) setError(r.message);
    await onChanged();
    setBusy(false);
  };
  const decline = async () => {
    if (await confirmAction(t('store.declineTitle'), t('store.declineBody'), t('action.decline'))) await run(apis.store.answer(order.id, false));
  };
  const pickup = order.fulfilment === 'pickup';
  const accepted = order.status === 'accepted';
  const driver = drivers.find((d) => d.driverId === order.driverId);
  return (
    <Card>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', columnGap: spacing.sm }}>
        <H2>{bookingId(order.id)}</H2>
        <Muted>{order.declinedAtMs === null ? t('store.waiting', { count: minutesSince(order.createdAtMs, nowMs) }) : t('store.declinedAgo', { count: minutesSince(order.declinedAtMs, nowMs) })}</Muted>
      </View>
      <Muted>{t(pickup ? 'store.pickup' : 'store.delivery')}{order.list === 'on_my_way' ? ` · ${statusLabel[order.status]}` : ''}</Muted>
      {order.items.map((i, n) => (
        <View key={n}>
          <H3>{i.quantity} × {i.title}</H3>
          {i.choices ? <Muted>{i.choices}</Muted> : null}
        </View>
      ))}
      {order.collectMinor !== null ? <Text style={{ ...nativeText.body }}>{t('store.collect', { amount: formatMoney(order.collectMinor, order.currency) })}</Text> : null}
      {order.list === 'new' ? (
        <>
          <Button label={t('action.accept')} disabled={busy} onPress={() => { void run(apis.store.answer(order.id, true)); }} />
          <Button label={t('action.decline')} variant="secondary" disabled={busy} onPress={() => { void decline(); }} />
        </>
      ) : null}
      {order.list !== 'new' && order.list !== 'declined' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
      {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
      {order.list === 'preparing' ? <Button label={t('order.status.ready')} disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, true)); }} /> : null}
      {order.list === 'ready' && pickup ? <HandOver order={order} onChanged={onChanged} /> : null}
      {order.list === 'ready' && accepted ? <Button label={t('store.preparing')} variant="secondary" disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, false)); }} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {assigning ? <AssignSheet order={order} drivers={drivers} onChanged={onChanged} onClose={() => setAssigning(false)} /> : null}
    </Card>
  );
};
