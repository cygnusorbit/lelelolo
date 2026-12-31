import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, nativeText, radius, scaledToText, sizes, spacing } from '@lelelolo/tokens';
import { formatMoney, minutesSince, statusLabel, teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { AppIcon, bookingId, Button, cardBoxStyle, confirmAction, H2, H3, Muted } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';
import { AssignSheet } from './AssignSheet';
import { HandOver } from './HandOver';

/** One order in one of the lists: booking number, way and waiting time on top with the big queue number at the right, the items, then the buttons (under the items, or beside them on a wide card), with what can be done next (nothing for a declined one): Accept or Decline, Ready, Assign, and handing over a pickup. */
export const OrderCard = ({ order, drivers, nowMs, wide, accent, soft, onChanged }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; nowMs: number; wide: boolean; accent: string; soft: string; onChanged: () => Promise<void> }) => {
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
  const line = { borderColor: colors.border };
  const time = order.declinedAtMs === null ? t('store.waiting', { count: minutesSince(order.createdAtMs, nowMs) }) : t('store.declinedAgo', { count: minutesSince(order.declinedAtMs, nowMs) });
  return (
    <View style={{ ...cardBoxStyle(), padding: 0, gap: 0, overflow: 'hidden' }}>
      <View style={{ ...line, borderBottomWidth: sizes.borderThin, flexDirection: 'row' }}>
        <View style={{ flex: 1, flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', columnGap: spacing.md, rowGap: spacing.xs, padding: spacing.md }}>
          <H2 numberOfLines={1}>{bookingId(order.id)}</H2>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, paddingHorizontal: spacing.sm, paddingVertical: spacing.xs, borderRadius: radius.pill, backgroundColor: colors.primarySoft }}>
            <AppIcon name={pickup ? 'bag-handle-outline' : 'bicycle-outline'} color={colors.primaryInk} />
            <Text style={{ ...nativeText.label, color: colors.primaryInk }}>{t(pickup ? 'store.pickup' : 'store.delivery')}{order.list === 'on_my_way' ? ` · ${statusLabel[order.status]}` : ''}</Text>
          </View>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.xs, marginLeft: 'auto' }}>
            <AppIcon name="time-outline" color={colors.textMuted} />
            <Muted>{time}</Muted>
          </View>
        </View>
        {order.queue === null ? null : (
          <View style={{ minWidth: wide ? sizes.cardPhoto : sizes.queueNumber, paddingHorizontal: spacing.sm, alignItems: 'center', justifyContent: 'center', backgroundColor: soft }}>
            <Text style={{ ...nativeText.h1, color: accent, fontSize: scaledToText(sizes.queueNumber), lineHeight: scaledToText(sizes.tile) }}>{order.queue}</Text>
          </View>
        )}
      </View>
      <View style={{ flexDirection: wide ? 'row' : 'column' }}>
        <View style={{ flex: wide ? 1 : undefined }}>
          {order.items.map((i, n) => (
            <View key={n} style={{ ...line, borderTopWidth: n === 0 ? 0 : sizes.borderThin, flexDirection: 'row', gap: spacing.md, padding: spacing.md }}>
              <View style={{ minWidth: sizes.rowIcon, minHeight: sizes.rowIcon, borderRadius: radius.sm, backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center' }}>
                <H3>{i.quantity}×</H3>
              </View>
              <View style={{ flex: 1, justifyContent: 'center' }}>
                <H3>{i.title}</H3>
                {i.choices ? <Muted>{i.choices}</Muted> : null}
              </View>
            </View>
          ))}
          {order.collectMinor !== null ? (
            <View style={{ ...line, borderTopWidth: sizes.borderThin, borderBottomWidth: wide ? sizes.borderThin : 0, flexDirection: 'row', alignItems: 'center', gap: spacing.md, padding: spacing.md }}>
              <View style={{ width: sizes.rowIcon, alignItems: 'center' }}><AppIcon name="cash-outline" color={colors.success} /></View>
              <Text style={{ ...nativeText.h3, flex: 1 }}>{t('store.collect', { amount: formatMoney(order.collectMinor, order.currency) })}</Text>
            </View>
          ) : null}
        </View>
        {order.list === 'declined' ? null : (
          <View style={{ ...line, borderTopWidth: wide ? 0 : sizes.borderThin, borderLeftWidth: wide ? sizes.borderThin : 0, width: wide ? sizes.orderCard : undefined, gap: spacing.sm, padding: spacing.md }}>
            {order.list === 'new' ? (
              <>
                <Button label={t('action.accept')} disabled={busy} onPress={() => { void run(apis.store.answer(order.id, true)); }} />
                <Button label={t('action.decline')} variant="secondary" disabled={busy} onPress={() => { void decline(); }} />
              </>
            ) : null}
            {order.list !== 'new' && !pickup ? <Muted>{driver ? t('team.assign.to', { name: teamMemberLabel(driver) }) : t('store.noDriver')}</Muted> : null}
            {accepted && !pickup ? <Button label={t('team.assign.title')} variant="secondary" disabled={busy} onPress={() => setAssigning(true)} /> : null}
            {order.list === 'preparing' ? <Button label={t('order.status.ready')} disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, true)); }} /> : null}
            {order.list === 'ready' && pickup ? <HandOver order={order} onChanged={onChanged} /> : null}
            {order.list === 'ready' && accepted ? <Button label={t('store.preparing')} variant="secondary" disabled={busy} onPress={() => { void run(apis.store.setReady(order.id, false)); }} /> : null}
            {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
          </View>
        )}
      </View>
      {assigning ? <AssignSheet order={order} drivers={drivers} onChanged={onChanged} onClose={() => setAssigning(false)} /> : null}
    </View>
  );
};
