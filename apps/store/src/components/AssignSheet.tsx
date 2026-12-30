import { useState } from 'react';
import { Modal, ScrollView, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { teamMemberLabel, type StoreDriverView, type StoreOrderView } from '@lelelolo/types';
import { BottomSheet, ToggleSwitch } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Manual: Shop staff (or the vendor) choose the driver of the Team for this order. One slide toggle per driver, as Assign in the vendor app. */
export const AssignSheet = ({ order, drivers, onChanged, onClose }: { order: StoreOrderView; drivers: readonly StoreDriverView[]; onChanged: () => Promise<void>; onClose: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const assign = async (driverId: string | null) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.orders.assign(order.id, driverId);
    if (r.ok) await onChanged(); else setError(r.message);
    setBusy(false);
    if (r.ok && driverId !== null) onClose();
  };
  return (
    <Modal transparent animationType="slide" onRequestClose={onClose}>
      <BottomSheet title={t('team.assign.title')} closeLabel={t('common.cancel')} onClose={onClose}>
        <ScrollView contentContainerStyle={{ paddingHorizontal: spacing.lg, paddingBottom: spacing.xl, gap: spacing.sm }}>
          <Text style={{ ...nativeText.bodyMuted }}>{t(drivers.length === 0 ? 'store.noTeam' : 'store.assignHelp')}</Text>
          {drivers.map((d) => (
            <ToggleSwitch
              key={d.driverId}
              label={`${teamMemberLabel(d)} · ${d.openJobs > 0 ? t('team.busy', { count: d.openJobs }) : t('team.free')}`}
              value={order.driverId === d.driverId}
              disabled={busy}
              onValueChange={(on) => { void assign(on ? d.driverId : null); }}
            />
          ))}
          {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
        </ScrollView>
      </BottomSheet>
    </Modal>
  );
};
