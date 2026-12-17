import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { teamMemberLabel, type OrderView, type TeamMemberView } from '@lelelolo/types';
import { Card, ToggleSwitch } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/**
 * Assign (vendor): who does this accepted order. One slide toggle per Team driver; turning one on gives them the job (and turns the others off),
 * turning it off, or leaving all off, means the vendor does it. Once the job is on its way the card only says who has it.
 */
export const AssignOrder = ({ order, onChanged }: { order: OrderView; onChanged: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [members, setMembers] = useState<TeamMemberView[] | null>(null);
  const [driverName, setDriverName] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const assignedId = order.assignedDriverId;

  useEffect(() => {
    if (!apis || order.status === 'requested' || order.status === 'cancelled') return;
    void apis.team.myTeam().then((r) => setMembers(r.ok ? r.data.members : []));
  }, [apis, order.status]);
  useEffect(() => {
    if (!apis || assignedId === null || order.status === 'accepted') { setDriverName(null); return; }
    void apis.orders.people(order.id).then((r) => setDriverName(r.ok && r.data.driver ? r.data.driver.name : null));
  }, [apis, order.id, order.status, assignedId]);

  if (members === null || (members.length === 0 && assignedId === null)) return null;
  const assign = async (driverId: string | null) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.orders.assign(order.id, driverId);
    setBusy(false);
    if (r.ok) onChanged(); else setError(r.message);
  };
  const assigned = members.find((m) => m.driverId === assignedId);
  const who = assigned ? teamMemberLabel(assigned) : (driverName ?? '');

  if (order.status !== 'accepted') {
    return <Card><Text style={{ ...nativeText.bodyMuted }}>{assignedId === null ? t('team.assign.mine') : t('team.assign.to', { name: who })}</Text></Card>;
  }
  return (
    <Card>
      <Text style={{ ...nativeText.h2 }}>{t('team.assign.title')}</Text>
      <Text style={{ ...nativeText.caption }}>{t('team.assign.help')}</Text>
      <View style={{ gap: spacing.sm }}>
        {members.map((m) => (
          <ToggleSwitch key={m.driverId} label={teamMemberLabel(m)} value={assignedId === m.driverId} disabled={busy} onValueChange={(on) => { void assign(on ? m.driverId : null); }} />
        ))}
      </View>
      <Text style={{ ...nativeText.caption }}>{assignedId === null ? t('team.assign.mine') : t('team.assign.to', { name: who })}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
    </Card>
  );
};
