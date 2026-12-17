"""Phase 36B: Assign and Driver mode screens in the vendor app. Plan: MASTER_PLAN Release 1.5 "Vendor's own drivers and team" (line 236).
Vendor: an Assign card on an accepted order (one slide toggle per Team driver; all off = the vendor does it). Driver: Home lists only their jobs; the order screen
shows the customer's name, On my way (live pin), Arrived, Start work, photos and Mark done with the completion code; no cancel, extras, payment, chat or reviews.
Drivers see only the Orders and Account tabs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _i18nlib import I18nPatch

p = I18nPatch("173_assign-screens")

# ---- types: what a driver can press
p.replace_once("packages/types/src/orderView.ts",
               "  return [...next[status]];\n};\n",
               """  return [...next[status]];
};

/** A driver moves a job forward only: no Accept, Decline or Cancel (the vendor does those; the database enforces it, migration 0048). */
export const driverActions = (status: OrderStatus, proofPhotoCount: number): OrderAction[] =>
  vendorActions(status, proofPhotoCount).filter((a) => a.to !== 'cancelled' && a.to !== 'accepted');
""", done_if="export const driverActions")
p.create("packages/types/src/driverActions.test.ts", r"""import { describe, expect, it } from 'vitest';
import { driverActions } from './orderView';

describe('driverActions', () => {
  it('lets a driver go on the way, arrive, start and finish, never cancel or accept', () => {
    expect(driverActions('accepted', 0).map((a) => a.to)).toEqual(['on_the_way', 'started']);
    expect(driverActions('on_the_way', 0).map((a) => a.to)).toEqual(['arrived']);
    expect(driverActions('arrived', 0).map((a) => a.to)).toEqual(['started']);
    expect(driverActions('started', 1).map((a) => a.to)).toEqual(['done']);
    expect(driverActions('requested', 0)).toEqual([]);
    expect(driverActions('done', 1)).toEqual([]);
  });
  it('blocks Done until a proof photo is added', () => {
    expect(driverActions('started', 0)[0]?.blockedReason).toBeDefined();
    expect(driverActions('started', 1)[0]?.blockedReason).toBeUndefined();
  });
});
""")

# ---- vendor app components
p.create("apps/vendor/src/components/AssignOrder.tsx", r"""import { useEffect, useState } from 'react';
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
""")
p.create("apps/vendor/src/components/JobCustomer.tsx", r"""import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { Card } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Driver mode: the customer's name on an assigned job (no phone number: the chat and the phone stay with the vendor). */
export const JobCustomer = ({ orderId }: { orderId: string }) => {
  const t = useT();
  const apis = useApis();
  const [name, setName] = useState<string | null>(null);
  useEffect(() => {
    if (!apis) return;
    void apis.orders.people(orderId).then((r) => setName(r.ok ? r.data.customerName : null));
  }, [apis, orderId]);
  if (name === null || name.trim() === '') return null;
  return <Card><Text style={{ ...nativeText.h3 }}>{t('job.customer', { name })}</Text></Card>;
};
""")
p.replace_once("apps/vendor/src/components/OrderTrust.tsx",
               "export const OrderTrust = ({ order, onChanged }: { order: OrderView; onChanged: () => void }) => {",
               "export const OrderTrust = ({ order, onChanged, driver = false }: { order: OrderView; onChanged: () => void; driver?: boolean }) => {", done_if="driver = false")
p.replace_once("apps/vendor/src/components/OrderTrust.tsx",
               "  return (\n    <>\n      <CancelReasonNote order={order} />",
               "  // A driver only enters the completion code; payment, cancellation notes and disputes belong to the vendor.\n  if (driver) return <CompletionCard role=\"vendor\" order={order} code={null} onConfirm={(code) => after(apis.trust.confirmCompletion(order.id, code ?? ''))} />;\n  return (\n    <>\n      <CancelReasonNote order={order} />", done_if="if (driver) return")

# ---- order screen
O = "apps/vendor/app/orders/[id].tsx"
p.replace_once(O, "import { canProposeExtra, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';",
               "import { canProposeExtra, driverActions, photoKinds, photoLabel, vendorActions, type OrderAction } from '@lelelolo/types';", done_if="driverActions, photoKinds")
p.replace_once(O, "import { useApis, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';",
               "import { useApis, useAuth, useOrderDetail, useOrderPhotos } from '../../src/state/AuthProvider';", done_if="useAuth, useOrderDetail")
p.replace_once(O, "import { OrderTrust } from '../../src/components/OrderTrust';",
               "import { AssignOrder } from '../../src/components/AssignOrder';\nimport { JobCustomer } from '../../src/components/JobCustomer';\nimport { OrderTrust } from '../../src/components/OrderTrust';", done_if="AssignOrder }")
p.replace_once(O, "  const apis = useApis();\n  const { detail, conversationId", "  const apis = useApis();\n  const { userId } = useAuth();\n  const { detail, conversationId", done_if="const { userId } = useAuth();")
p.replace_once(O, "  const actions = vendorActions(order.status, order.proofPhotoCount);\n",
               "  // Someone who is not the order's vendor but can open it is the Team driver it was assigned to (Driver mode).\n  const isDriver = userId !== null && order.vendorId !== userId;\n  const actions = (isDriver ? driverActions : vendorActions)(order.status, order.proofPhotoCount);\n", done_if="const isDriver")
p.replace_once(O, "      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />\n",
               "      <OrderDetailView order={order} items={detail.items} extras={detail.extras} />\n      {isDriver ? <JobCustomer orderId={order.id} /> : <AssignOrder order={order} onChanged={() => { void reload(); }} />}\n", done_if="<JobCustomer orderId")
p.replace_once(O, "      {canProposeExtra(order.status) ? (", "      {!isDriver && canProposeExtra(order.status) ? (", done_if="!isDriver && canProposeExtra")
p.replace_once(O, "      <OrderTrust order={order} onChanged={() => { void reload(); }} />\n      {order.status === 'done' ? <RateCustomer orderId={order.id} /> : null}\n      <Safety otherUserId={order.customerId} orderId={order.id} />\n      {conversationId ? <Button",
               "      <OrderTrust order={order} driver={isDriver} onChanged={() => { void reload(); }} />\n      {!isDriver && order.status === 'done' ? <RateCustomer orderId={order.id} /> : null}\n      {isDriver ? null : <Safety otherUserId={order.customerId} orderId={order.id} />}\n      {!isDriver && conversationId ? <Button", done_if="driver={isDriver}")

# ---- Driver mode Home: the driver's jobs
D = "apps/vendor/src/components/DriverHome.tsx"
p.replace_once(D, "import { useState } from 'react';\nimport { Text } from 'react-native';",
               "import { useFocusEffect, useRouter } from 'expo-router';\nimport { useCallback, useState } from 'react';\nimport { Text, View } from 'react-native';", done_if="useFocusEffect, useRouter")
p.replace_once(D, "import { nativeText } from '@lelelolo/tokens';\nimport type { DriverInfoView } from '@lelelolo/types';\nimport { Button, Card, EmptyState, Screen, confirmAction } from '@lelelolo/ui';\nimport { useApis } from '../state/AuthProvider';",
               "import { nativeText, spacing } from '@lelelolo/tokens';\nimport { sortOrdersForInbox, type DriverInfoView } from '@lelelolo/types';\nimport { Button, Card, EmptyState, OrderListItem, Screen, confirmAction } from '@lelelolo/ui';\nimport { useApis, useOrders } from '../state/AuthProvider';", done_if="OrderListItem, Screen")
p.replace_once(D, "  const apis = useApis();\n  const [busy",
               "  const apis = useApis();\n  const router = useRouter();\n  const { orders, error: loadError, reload } = useOrders();\n  useFocusEffect(useCallback(() => { void reload(); }, [reload]));\n  const [busy", done_if="const router = useRouter();")
p.replace_once(D, "      <EmptyState title={t('driver.noJobs')} help={t('driver.noJobsHelp', { shop })} />\n",
               """      {loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{loadError}</Text> : null}
      {orders !== null && orders.length === 0 ? <EmptyState title={t('driver.noJobs')} help={t('driver.noJobsHelp', { shop })} /> : null}
      {orders && orders.length > 0 ? (
        <View style={{ gap: spacing.md }}>
          <Text style={{ ...nativeText.h2 }}>{t('driver.jobs')}</Text>
          {sortOrdersForInbox(orders).map((o) => (
            <OrderListItem key={o.id} order={o} title={t('vo.itemTitle')} onPress={() => router.push({ pathname: '/orders/[id]', params: { id: o.id } })} />
          ))}
        </View>
      ) : null}
""", done_if="driver.jobs")

# ---- tabs and Account for a driver
T = "apps/vendor/app/(tabs)/_layout.tsx"
p.replace_once(T, "import { useAuth, useInbox } from '../../src/state/AuthProvider';\n", "import { useAuth, useInbox } from '../../src/state/AuthProvider';\nimport { useDriverMode } from '../../src/state/driverMode';\n", done_if="useDriverMode")
p.replace_once(T, "  const { items, reload } = useInbox();\n", "  const { items, reload } = useInbox();\n  const isDriver = Boolean(useDriverMode()); // Driver mode shows only Home, Orders and Account\n", done_if="const isDriver")
p.replace_once(T, "options={{ title: t('tab.jobs'),", "options={{ href: isDriver ? null : undefined, title: t('tab.jobs'),", done_if="href: isDriver ? null : undefined, title: t('tab.jobs')")
p.replace_once(T, "options={{ title: t('tab.messages'),", "options={{ href: isDriver ? null : undefined, title: t('tab.messages'),", done_if="href: isDriver ? null : undefined, title: t('tab.messages')")
A = "apps/vendor/app/(tabs)/account.tsx"
p.replace_once(A, "import { useSignOut } from '../../src/state/PushRegistration';\n", "import { useDriverMode } from '../../src/state/driverMode';\nimport { useSignOut } from '../../src/state/PushRegistration';\n", done_if="useDriverMode")
p.replace_once(A, "  const beta = useBetaInfo();\n", "  const beta = useBetaInfo();\n  const isDriver = Boolean(useDriverMode()); // a driver has no shop, so the shop entries are hidden\n", done_if="const isDriver")
p.replace_once(A, "      <SectionHeader title={t('account.shop')} />\n      <MenuGroup>\n", "      {isDriver ? null : <SectionHeader title={t('account.shop')} />}\n      {isDriver ? null : <MenuGroup>\n", done_if="{isDriver ? null : <MenuGroup>")
p.replace_once(A, "<MenuRow icon=\"star-outline\" label={t('review.title')} onPress={() => router.push('/reviews')} />\n      </MenuGroup>\n", "<MenuRow icon=\"star-outline\" label={t('review.title')} onPress={() => router.push('/reviews')} />\n      </MenuGroup>}\n", done_if="</MenuGroup>}")

# ---- texts
for k, e, th in [
 ('team.assign.title', 'Assign', 'มอบหมาย'),
 ('team.assign.help', 'Choose who does this job. Turn a driver on to give them the job, or leave all off to do it yourself.', 'เลือกว่าใครทำงานนี้ เปิดชื่อคนขับเพื่อมอบงานให้ หรือปิดทั้งหมดเพื่อทำเอง'),
 ('team.assign.mine', 'You do this job yourself.', 'คุณทำงานนี้เอง'),
 ('team.assign.to', 'Assigned to {{name}}', 'มอบหมายให้ {{name}}'),
 ('job.customer', 'Customer: {{name}}', 'ลูกค้า: {{name}}'),
 ('driver.jobs', 'Your jobs', 'งานของคุณ'),
]:
    p.add(k, e, th)

# ---- docs
p.replace_once("docs/STATUS.md", "- Phase 36A (2026-12-15):",
               "- Phase 36B (2026-12-15): Assign and Driver mode screens in the vendor app (no new migration; needs 0046 to 0048 on TEST): **Assign** card on an accepted order (a slide toggle per Team driver, all off = the vendor does it; read-only line once the job is on its way); Driver mode Home lists the driver's jobs; the order screen for a driver shows the customer's name, **On my way** with the live pin, Arrived, Start work, photos and Mark done, and the completion code box; a driver sees no cancel, extras, payment, chat, reviews or Safety, and only the Home, Orders and Account tabs (Account hides the shop entries). Not verified on a phone. Gaps: no Safety (SOS) for drivers (the database only lets the vendor or customer raise it), no push to the driver when assigned, no driver photo. Phase 36C: the customer sees the driver.\n- Phase 36A (2026-12-15):", done_if="Phase 36B (2026-12-15)")
p.replace_once("readme.txt", "  == Unreleased (goes into the next major push) ==\n",
               "  == Unreleased (goes into the next major push) ==\n  2026-12-15  Phase 36B: Assign and Driver mode screens in the vendor app. The vendor gives an accepted order to a Team driver with a slide toggle; the driver's Home lists only their jobs and the order screen lets them go on the way (live pin), arrive, start, add photos, enter the completion code and finish. Drivers do not see cancel, extras, payment, chat or reviews. Customer view of the driver comes next (36C).\n", done_if="Phase 36B: Assign")
p.finish()
