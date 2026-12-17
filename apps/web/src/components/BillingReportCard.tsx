'use client';
import { useState } from 'react';
import { BillingReportSchema, formatPlanPrice, parsePriceInput, refundableMinor, type BillingReport } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { callBillingFunction } from '../lib/billingCall';
import { useLoad } from '../lib/useLoad';
import { Button, Card, Field, H2, Muted, Notice, Row, Table } from './ui';

type Line = BillingReport['invoices'][number];
type RefundAnswer = { refunded_minor: number; commissions_voided: number; commission_already_paid: boolean };
const day = (iso: string) => iso.slice(0, 10);

/**
 * The Master's billing report: recurring revenue, cash after refunds, who is not paying yet, and the latest payments with a refund button.
 * Revenue figures use today's prices from the billing settings and the settings currency. A refund goes to Stripe and is recorded here at once.
 */
export const BillingReportCard = () => {
  const client = getClient();
  const report = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('get_billing_report');
    if (error) return { data: null, error };
    const parsed = BillingReportSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'The billing report could not be read.' } };
  });
  const [open, setOpen] = useState<string | null>(null);
  const [amount, setAmount] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);

  const refund = async (line: Line) => {
    if (!client) return;
    const typed = amount.trim() === '' ? null : parsePriceInput(amount);
    if (amount.trim() !== '' && (typed === null || typed > refundableMinor(line))) { setMessage({ kind: 'error', text: 'Write an amount more than zero and no more than what is left of the payment, or leave it empty to refund what is left.' }); return; }
    setBusy(true); setMessage(null);
    const answer = await callBillingFunction<RefundAnswer>(client, 'billing-refund', typed === null ? { invoice: line.invoice } : { invoice: line.invoice, amount_minor: typed });
    setBusy(false);
    if (answer.error || !answer.data) { setMessage({ kind: 'error', text: answer.error ?? 'The refund did not go through.' }); return; }
    const note = answer.data.commissions_voided > 0 ? ' The affiliate commission for it was cancelled.' : answer.data.commission_already_paid ? ' The affiliate commission was already paid out, so it was not changed.' : '';
    setMessage({ kind: 'ok', text: `Refunded. ${formatPlanPrice(answer.data.refunded_minor, line.currency)} of this payment is now refunded.${note}` });
    setOpen(null); setAmount('');
    await report.reload();
  };

  const r = report.data;
  const money = (minor: number, currency: string) => formatPlanPrice(minor, currency.toUpperCase());
  return (
    <Card title="Billing report">
      <Muted>Recurring revenue counts paying vendors and franchises that are not set to cancel, at today's prices. Cash is the last 30 days of payments minus refunds. A refund never shortens a vendor's Pro dates.</Muted>
      {report.error ? <Notice kind="error">{report.error}</Notice> : null}
      {message ? <Notice kind={message.kind}>{message.text}</Notice> : null}
      {r ? (
        <>
          {!r.billing_on ? <Notice kind="info">Billing is off. Nothing is being sold; these numbers only show earlier test payments.</Notice> : null}
          <Table head={['Number', 'Now']} empty="" rows={[
            ['Recurring revenue a month', money(r.mrr_minor, r.currency)],
            ['Paying vendors (Pro)', String(r.provider_subscribers)],
            ['Franchises: Standard / White-label', `${r.standard_franchises} / ${r.white_label_franchises}`],
            ['Set to cancel at period end', String(r.cancelling)],
            ['Pro set by hand (not paying)', String(r.pro_by_hand)],
            ['Cash, last 30 days', money(r.revenue_30d_minor, r.currency)],
            ['Refunded, last 30 days', money(r.refunded_30d_minor, r.currency)],
          ]} />
          <H2>Payments that did not go through</H2>
          <Muted>Stripe tries the card again on its own schedule and the person gets a notice each time. A row disappears when the invoice is paid.</Muted>
          <Table head={['Who', 'Kind', 'Amount', 'Tries', 'Last try']} empty="No unpaid invoices."
            rows={r.failures.map((f) => [f.who ?? 'Unknown', f.kind === 'franchise' ? 'Franchise' : 'Vendor', money(f.amount_minor, f.currency), String(f.attempts), day(f.last_failed_at)])} />
          <H2>Latest payments</H2>
          <Table head={['Who', 'Kind', 'Paid', 'Refunded', 'Date', '']} empty="No payments yet."
            rows={r.invoices.map((i) => [i.who ?? 'Unknown', i.kind === 'franchise' ? 'Franchise' : 'Vendor', money(i.amount_minor, i.currency), i.refunded_minor > 0 ? money(i.refunded_minor, i.currency) : '', day(i.paid_at),
              refundableMinor(i) > 0 ? <Button key={i.invoice} label={open === i.invoice ? 'Close' : 'Refund'} variant="secondary" disabled={busy} onClick={() => { setOpen(open === i.invoice ? null : i.invoice); setAmount(''); setMessage(null); }} /> : 'Fully refunded'])} />
          {r.invoices.filter((i) => i.invoice === open).map((i) => (
            <Row key={i.invoice}>
              <Field kind="money" currency={i.currency} label={`Refund for ${i.who ?? 'this payment'} (up to ${money(refundableMinor(i), i.currency)}; empty = all that is left)`} inputMode="decimal" value={amount} onChange={setAmount} placeholder={String(refundableMinor(i) / 100)} maxLength={10} />
              <Button label={busy ? 'Refunding...' : 'Confirm refund'} disabled={busy} onClick={() => { void refund(i); }} />
            </Row>
          ))}
        </>
      ) : null}
    </Card>
  );
};
