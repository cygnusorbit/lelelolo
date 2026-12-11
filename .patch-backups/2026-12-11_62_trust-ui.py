"""Phase 10 (screens): TrustViews in packages/ui, OrderTrust + Reschedule in the customer app, OrderTrust in the vendor app, reliability on the order screens.
Follows: PlatformViews.tsx / ReviewViews.tsx (shared views take plain props, apps pass actions), tokens only.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_62_trust-ui.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_62_trust-ui")

VIEWS = r'''import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { isCompletionCode, jobStarted, paymentStep, type OrderView, type Reliability } from '@lelelolo/types';
import { Button } from './Button';
import { Card } from './Card';
import { confirmAction } from './confirm';
import { TextField } from './TextField';

type Outcome = { ok: boolean; message?: string };
type Run = (job: () => Promise<Outcome>) => Promise<void>;

/** Runs one action at a time and shows what went wrong under the buttons. */
const useRun = (): { run: Run; busy: boolean; error: string | null } => {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const run: Run = async (job) => {
    if (busy) return;
    setBusy(true); setError(null);
    const r = await job();
    setBusy(false);
    if (!r.ok) setError(r.message ?? null);
  };
  return { run, busy, error };
};
const Note = ({ text, danger = false }: { text: string; danger?: boolean }) => (
  <Text accessibilityLiveRegion="polite" style={{ color: danger ? colors.danger : colors.textMuted, fontSize: fontSizes.body }}>{text}</Text>
);

/** "Reliability 92% (11 done, 1 missed)" or a line for new providers. */
export const ReliabilityBadge = ({ reliability }: { reliability: Reliability | null }) => {
  const t = useT();
  if (!reliability) return null;
  return <Note text={reliability.score === null ? t('trust.reliability.new') : t('trust.reliability', { score: reliability.score, done: reliability.doneCount, strikes: reliability.strikeCount })} />;
};

/** Customer: shows the private 4-digit code and the "Job done" button. Provider: asks for the code. */
export const CompletionCard = ({ role, order, code, onConfirm }: { role: 'customer' | 'vendor'; order: OrderView; code: string | null; onConfirm: (code?: string) => Promise<Outcome> }) => {
  const t = useT();
  const { run, busy, error } = useRun();
  const [typed, setTyped] = useState('');
  if (!jobStarted(order) || order.status === 'cancelled') return null;
  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{t('trust.done.confirmed')}</Text>
      {order.completionConfirmed ? (
        <Note text={order.completionMethod === 'code' ? t('trust.done.byCode') : t('trust.done.byCustomer')} />
      ) : role === 'customer' ? (
        <>
          {code ? <Text accessibilityLabel={t('trust.code.title')} style={{ color: colors.text, fontSize: fontSizes.headline, fontWeight: '700', letterSpacing: spacing.sm }}>{code}</Text> : null}
          <Note text={t('trust.code.help')} />
          <Button label={t('trust.done.customer')} onPress={() => { void run(() => onConfirm()); }} disabled={busy} />
        </>
      ) : (
        <>
          <TextField label={t('trust.code.enter')} value={typed} onChangeText={setTyped} keyboardType="number-pad" maxLength={4} />
          <Button label={t('trust.code.submit')} onPress={() => { void run(() => onConfirm(typed)); }} disabled={busy || !isCompletionCode(typed)} />
        </>
      )}
      {error ? <Note text={error} danger /> : null}
    </Card>
  );
};

/** Payment is settled by both sides: the provider says "received", the customer confirms. */
export const PaymentCard = ({ role, order, onMark, onConfirm }: { role: 'customer' | 'vendor'; order: OrderView; onMark: () => Promise<Outcome>; onConfirm: () => Promise<Outcome> }) => {
  const t = useT();
  const { run, busy, error } = useRun();
  const step = paymentStep(order);
  if (step === 'none' || order.status === 'cancelled') return null;
  return (
    <Card>
      {step === 'settled' ? <Note text={t('trust.pay.settled')} /> : null}
      {step === 'vendorMarks' && role === 'vendor' ? <Button label={t('trust.pay.mark')} onPress={() => { void run(onMark); }} disabled={busy} /> : null}
      {step === 'vendorMarks' && role === 'customer' ? <Note text={t('trust.pay.waiting')} /> : null}
      {step === 'customerConfirms' && role === 'customer' ? (<><Note text={t('trust.pay.marked')} /><Button label={t('trust.pay.confirm')} onPress={() => { void run(onConfirm); }} disabled={busy} /></>) : null}
      {step === 'customerConfirms' && role === 'vendor' ? <Note text={t('trust.pay.vendorWaiting')} /> : null}
      {error ? <Note text={error} danger /> : null}
    </Card>
  );
};

/** The shows-up guarantee: the customer reports a provider who did not come, once the grace time has passed. */
export const NoShowCard = ({ onReport }: { onReport: () => Promise<Outcome> }) => {
  const t = useT();
  const { run, busy, error } = useRun();
  return (
    <Card>
      <Button label={t('trust.noShow.report')} variant="secondary" disabled={busy} onPress={() => { void run(async () => (await confirmAction(t('trust.noShow.ask'), t('trust.noShow.body'), t('trust.noShow.report'))) ? onReport() : { ok: true }); }} />
      {error ? <Note text={error} danger /> : null}
    </Card>
  );
};

/** Why an order was cancelled, when it was not the customer's own choice. */
export const CancelReasonNote = ({ order }: { order: OrderView }) => {
  const t = useT();
  if (order.status !== 'cancelled') return null;
  if (order.cancelReason === 'vendor_no_show') return <Note text={t('trust.cancelled.noShow')} danger />;
  if (order.cancelReason === 'vendor') return <Note text={t('trust.cancelled.vendor')} danger />;
  return null;
};
'''
p.create("packages/ui/src/TrustViews.tsx", VIEWS)
p.replace_once("packages/ui/src/index.ts", "export * from './PlatformViews';\n", "export * from './PlatformViews';\nexport * from './TrustViews';\n")

CUST = r'''import { useEffect, useState } from 'react';
import { useT } from '@lelelolo/i18n';
import { canReportNoShow, canReschedule, defaultOrderRules, type OrderRules, type OrderView, type Reliability } from '@lelelolo/types';
import { CancelReasonNote, CompletionCard, NoShowCard, PaymentCard, ReliabilityBadge } from '@lelelolo/ui';
import { useApis } from '../state/session';
import { Reschedule } from './Reschedule';

/** Everything about trust on the customer's order screen: the provider's reliability, rescheduling, the no-show report, the completion code and payment. */
export const OrderTrust = ({ order, onChanged }: { order: OrderView; onChanged: () => void }) => {
  const apis = useApis();
  const t = useT();
  const [code, setCode] = useState<string | null>(null);
  const [rules, setRules] = useState<OrderRules>(defaultOrderRules);
  const [reliability, setReliability] = useState<Reliability | null>(null);
  const [nowMs] = useState(() => Date.now());

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void (async () => {
      const [c, r, rel] = await Promise.all([apis.trust.completionCode(order.id), apis.trust.orderRules(), apis.trust.reliability([order.vendorId])]);
      if (!alive) return;
      if (c.ok) setCode(c.data);
      if (r.ok) setRules(r.data);
      if (rel.ok) setReliability(rel.data[0] ?? null);
    })();
    return () => { alive = false; };
  }, [apis, order.id, order.vendorId]);

  if (!apis) return null;
  const after = async (job: Promise<{ ok: boolean; message?: string }>) => { const r = await job; if (r.ok) onChanged(); return r; };
  void t;
  return (
    <>
      <ReliabilityBadge reliability={reliability} />
      <CancelReasonNote order={order} />
      {canReschedule(order, nowMs, rules.rescheduleWindowMinutes) ? <Reschedule order={order} windowMinutes={rules.rescheduleWindowMinutes} onChanged={onChanged} /> : null}
      {canReportNoShow(order, nowMs, rules.noShowGraceMinutes) ? <NoShowCard onReport={() => after(apis.trust.reportNoShow(order.id))} /> : null}
      <CompletionCard role="customer" order={order} code={code} onConfirm={() => after(apis.trust.confirmCompletion(order.id))} />
      <PaymentCard role="customer" order={order} onMark={async () => ({ ok: true })} onConfirm={() => after(apis.trust.confirmPayment(order.id))} />
    </>
  );
};
'''.replace("  const t = useT();\n","").replace("  void t;\n","").replace("import { useT } from '@lelelolo/i18n';\n","")
p.create("apps/customer/src/components/OrderTrust.tsx", CUST)

RESCHEDULE = r'''import { useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import {
  bookableStarts, formatDay, formatLocalTime, localMidnightMs, upcomingDays, utcOffsetMinutes, type OrderView, type TimeRange,
} from '@lelelolo/types';
import { Button, Card } from '@lelelolo/ui';
import type { BookingInfo } from '@lelelolo/supabase';
import { useApis } from '../state/session';

const DAYS_AHEAD = 7;

/** Choose another free time for a booked order. Uses the same working hours and busy times as ordering; the database checks again. */
export const Reschedule = ({ order, windowMinutes, onChanged }: { order: OrderView; windowMinutes: number; onChanged: () => void }) => {
  const t = useT();
  const apis = useApis();
  const [info, setInfo] = useState<BookingInfo | null>(null);
  const [busy, setBusy] = useState<TimeRange[]>([]);
  const [dayIndex, setDayIndex] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [nowMs] = useState(() => Date.now());

  useEffect(() => {
    if (!apis) return undefined;
    let alive = true;
    void (async () => {
      const b = await apis.orders.getBookingInfo(order.vendorId);
      if (!alive) return;
      if (!b.ok) { setError(b.message); return; }
      setInfo(b.data);
      const offset = utcOffsetMinutes(b.data.timeZone, nowMs);
      const first = upcomingDays(nowMs, offset, DAYS_AHEAD)[0];
      if (!first) return;
      const from = localMidnightMs(first, offset);
      const r = await apis.orders.busySlots(order.vendorId, from, from + DAYS_AHEAD * 86_400_000);
      if (alive && r.ok) setBusy(r.data.filter((x) => !(x.startMs === order.bookedStartMs && x.endMs === order.bookedEndMs)));
    })();
    return () => { alive = false; };
  }, [apis, order.vendorId, order.bookedStartMs, order.bookedEndMs, nowMs]);

  const offset = info ? utcOffsetMinutes(info.timeZone, nowMs) : 0;
  const days = useMemo(() => upcomingDays(nowMs, offset, DAYS_AHEAD), [nowMs, offset]);
  const day = days[dayIndex];
  const minutes = order.bookedStartMs !== null && order.bookedEndMs !== null ? Math.round((order.bookedEndMs - order.bookedStartMs) / 60_000) : 0;
  const starts = useMemo(
    () => (info && day && minutes > 0 ? bookableStarts({ schedule: info.schedule, day, utcOffsetMinutes: offset, durationMinutes: minutes, busy, nowMs }) : []),
    [info, day, minutes, busy, nowMs, offset],
  );

  const save = async (startMs: number) => {
    if (!apis || saving) return;
    setSaving(true); setError(null);
    const r = await apis.trust.reschedule(order.id, startMs);
    setSaving(false);
    if (r.ok) { setDone(true); onChanged(); } else setError(r.message);
  };

  return (
    <Card>
      <Text accessibilityRole="header" style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '600' }}>{t('trust.reschedule.title')}</Text>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('trust.reschedule.free', { minutes: windowMinutes })}</Text>
      {done ? <Text accessibilityLiveRegion="polite" style={{ color: colors.success, fontSize: fontSizes.body }}>{t('trust.reschedule.done')}</Text> : null}
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('trust.reschedule.pickDay')}</Text>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {days.map((d, i) => <Button key={`${d.year}-${d.month}-${d.day}`} label={formatDay(d)} variant={i === dayIndex ? 'primary' : 'secondary'} onPress={() => setDayIndex(i)} />)}
      </View>
      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('trust.reschedule.pickTime')}</Text>
      {starts.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('trust.reschedule.none')}</Text> : null}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
        {starts.map((s) => <Button key={s} label={formatLocalTime(s, offset)} variant="secondary" disabled={saving} onPress={() => { void save(s); }} />)}
      </View>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
    </Card>
  );
};
'''
p.create("apps/customer/src/components/Reschedule.tsx", RESCHEDULE)

VEND = r'''import { useEffect, useState } from 'react';
import type { OrderView } from '@lelelolo/types';
import { CancelReasonNote, CompletionCard, PaymentCard } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Provider side of trust: enter the customer's code, and mark the payment as received. */
export const OrderTrust = ({ order, onChanged }: { order: OrderView; onChanged: () => void }) => {
  const apis = useApis();
  if (!apis) return null;
  const after = async (job: Promise<{ ok: boolean; message?: string }>) => { const r = await job; if (r.ok) onChanged(); return r; };
  return (
    <>
      <CancelReasonNote order={order} />
      <CompletionCard role="vendor" order={order} code={null} onConfirm={(code) => after(apis.trust.confirmCompletion(order.id, code ?? ''))} />
      <PaymentCard role="vendor" order={order} onMark={() => after(apis.trust.markPaid(order.id))} onConfirm={async () => ({ ok: true })} />
    </>
  );
};
'''.replace("import { useEffect, useState } from 'react';\n","")
p.create("apps/vendor/src/components/OrderTrust.tsx", VEND)

p.replace_once("apps/customer/app/orders/[id].tsx", "import { OrderReview } from '../../src/components/OrderReview';", "import { OrderReview } from '../../src/components/OrderReview';\nimport { OrderTrust } from '../../src/components/OrderTrust';")
p.replace_once("apps/customer/app/orders/[id].tsx", "      {order.status === 'done' ? <OrderReview", "      <OrderTrust order={order} onChanged={() => { void reload(); }} />\n      {order.status === 'done' ? <OrderReview")
p.replace_once("apps/vendor/app/orders/[id].tsx", "import { RateCustomer } from '../../src/components/RateCustomer';", "import { OrderTrust } from '../../src/components/OrderTrust';\nimport { RateCustomer } from '../../src/components/RateCustomer';")
p.replace_once("apps/vendor/app/orders/[id].tsx", "      {order.status === 'done' ? <RateCustomer", "      <OrderTrust order={order} onChanged={() => { void reload(); }} />\n      {order.status === 'done' ? <RateCustomer")
p.finish()
print("\n".join(p.notes))
