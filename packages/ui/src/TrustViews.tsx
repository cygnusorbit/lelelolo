import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, spacing, nativeText } from '@lelelolo/tokens';
import { isCompletionCode, jobStarted, showsCodeAtCounter, paymentStep, type OrderView, type Reliability } from '@lelelolo/types';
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
  <Text accessibilityLiveRegion="polite" style={{ ...nativeText.body, color: danger ? colors.danger : colors.textMuted }}>{text}</Text>
);

/** "Reliability 92% (11 done, 1 missed)" or a line for new vendors. */
export const ReliabilityBadge = ({ reliability }: { reliability: Reliability | null }) => {
  const t = useT();
  if (!reliability) return null;
  return <Note text={reliability.score === null ? t('trust.reliability.new') : t('trust.reliability', { score: reliability.score, done: reliability.doneCount, strikes: reliability.strikeCount })} />;
};

/** Customer: shows the private 4-digit code and the "Job done" button. Vendor: asks for the code. */
export const CompletionCard = ({ role, order, code, onConfirm }: { role: 'customer' | 'vendor'; order: OrderView; code: string | null; onConfirm: (code?: string) => Promise<Outcome> }) => {
  const t = useT();
  const { run, busy, error } = useRun();
  const [typed, setTyped] = useState('');
  const atCounter = role === 'customer' && showsCodeAtCounter(order);
  if ((!jobStarted(order) && !atCounter) || order.status === 'cancelled') return null;
  // A finished order that was never confirmed has nothing left to confirm.
  if (order.status === 'done' && !order.completionConfirmed) return null;
  return (
    <Card>
      <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{order.completionConfirmed ? t('trust.done.confirmed') : t('trust.done.confirmTitle')}</Text>
      {order.completionConfirmed ? (
        <Note text={order.completionMethod === 'code' ? t('trust.done.byCode') : t('trust.done.byCustomer')} />
      ) : role === 'customer' ? (
        <>
          {code ? <Text accessibilityLabel={t('trust.code.title')} style={{ ...nativeText.h1, letterSpacing: spacing.sm }}>{code}</Text> : null}
          <Note text={t(atCounter ? 'trust.code.helpCounter' : 'trust.code.help')} />
          {atCounter ? null : <Button label={t('trust.done.customer')} onPress={() => { void run(() => onConfirm()); }} disabled={busy} />}
        </>
      ) : (
        <>
          <TextField kind="integer" label={t('trust.code.enter')} value={typed} onChangeText={setTyped} keyboardType="number-pad" maxLength={4} />
          <Button label={t('trust.code.submit')} onPress={() => { void run(() => onConfirm(typed)); }} disabled={busy || !isCompletionCode(typed)} />
        </>
      )}
      {error ? <Note text={error} danger /> : null}
    </Card>
  );
};

/** Payment is settled by both sides: the vendor says "received", the customer confirms. */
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

/** The shows-up guarantee: the customer reports a vendor who did not come, once the grace time has passed. */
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
