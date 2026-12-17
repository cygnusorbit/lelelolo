'use client';
import { useState } from 'react';
import { MyFranchiseBillingSchema, describeUnpaidStage, formatPlanPrice } from '@lelelolo/types';
import { getClient } from '../lib/supabase';
import { callBillingFunction } from '../lib/billingCall';
import { useLoad } from '../lib/useLoad';
import { Button, Card, Muted, Notice, Row } from './ui';

const day = (iso: string) => iso.slice(0, 10);
/** The database's answer for someone who is not franchise staff (for example the Master). */
const NO_FRANCHISE = 'This login has no franchise, so there is no franchise plan to show. Sign in as franchise staff to see it.';

/** The franchise's own plan and billing. Payment happens on Stripe's page; paying records the paid-until date and never changes the plan itself. */
export const FranchiseBillingCard = () => {
  const client = getClient();
  const [noFranchise, setNoFranchise] = useState(false);
  const mine = useLoad(async () => {
    if (!client) return { data: null, error: { message: 'not connected' } };
    const { data, error } = await client.rpc('my_franchise_billing');
    if (error && error.message.includes('only franchise staff')) { setNoFranchise(true); return { data: null, error: null }; }
    if (error) return { data: null, error };
    const parsed = MyFranchiseBillingSchema.safeParse(data);
    return parsed.success ? { data: parsed.data, error: null } : { data: null, error: { message: 'Your plan could not be read.' } };
  });
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  const open = async (mode: 'checkout' | 'portal') => {
    if (!client) return;
    setBusy(true); setProblem(null);
    const answer = await callBillingFunction<{ url?: string }>(client, 'billing-checkout', { mode, target: 'franchise' });
    setBusy(false);
    const url = answer.data?.url;
    if (answer.error || !url || !url.startsWith('https://')) { setProblem(answer.error ?? 'Stripe could not be opened. Try again in a moment.'); return; }
    window.location.assign(url);
  };

  const m = mine.data;
  return (
    <Card title="Plan and billing">
      {noFranchise ? <Notice kind="info">{NO_FRANCHISE}</Notice> : null}
      {mine.error ? <Notice kind="error">{mine.error}</Notice> : null}
      {problem ? <Notice kind="error">{problem}</Notice> : null}
      {m ? (
        <>
          {describeUnpaidStage(m) ? <Notice kind={m.unpaid_stage >= 3 ? 'error' : 'info'}>{describeUnpaidStage(m)}</Notice> : null}
          <Muted>{m.franchise} is on the {m.plan === 'white_label' ? 'White-label' : 'Standard'} plan.</Muted>
          {m.has_subscription
            ? <Muted>{m.cancel_at_period_end ? `Your subscription ends on ${m.paid_until ? day(m.paid_until) : 'the end of the paid period'} and will not renew.` : `Paid until ${m.paid_until ? day(m.paid_until) : 'the end of this period'}; it renews by itself.`}</Muted>
            : m.can_buy && m.price_minor !== null
              ? <Muted>{formatPlanPrice(m.price_minor, m.currency)} a month. You pay on Stripe's secure page; this site never sees your card.</Muted>
              : <Muted>The franchise plan is free for now. You will be told before any charge.</Muted>}
          <Row>
            {m.can_buy ? <Button label={busy ? 'Opening...' : 'Pay for the plan'} disabled={busy} onClick={() => { void open('checkout'); }} /> : null}
            {m.has_subscription ? <Button label={busy ? 'Opening...' : 'Manage plan'} variant="secondary" disabled={busy} onClick={() => { void open('portal'); }} /> : null}
          </Row>
        </>
      ) : null}
    </Card>
  );
};
