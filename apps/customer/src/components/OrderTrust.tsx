import { useEffect, useState } from 'react';
import { canReportNoShow, canReschedule, defaultOrderRules, type OrderRules, type OrderView, type Reliability } from '@lelelolo/types';
import { CancelReasonNote, CompletionCard, DisputeCard, NoShowCard, PaymentCard, ReliabilityBadge } from '@lelelolo/ui';
import { useApis } from '../state/session';
import { Reschedule } from './Reschedule';

/** Everything about trust on the customer's order screen: the provider's reliability, rescheduling, the no-show report, the completion code and payment. */
export const OrderTrust = ({ order, onChanged }: { order: OrderView; onChanged: () => void }) => {
  const apis = useApis();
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
  return (
    <>
      <ReliabilityBadge reliability={reliability} />
      <CancelReasonNote order={order} />
      {canReschedule(order, nowMs, rules.rescheduleWindowMinutes) ? <Reschedule order={order} windowMinutes={rules.rescheduleWindowMinutes} onChanged={onChanged} /> : null}
      {canReportNoShow(order, nowMs, rules.noShowGraceMinutes) ? <NoShowCard onReport={() => after(apis.trust.reportNoShow(order.id))} /> : null}
      <CompletionCard role="customer" order={order} code={code} onConfirm={() => after(apis.trust.confirmCompletion(order.id))} />
      <PaymentCard role="customer" order={order} onMark={async () => ({ ok: true })} onConfirm={() => after(apis.trust.confirmPayment(order.id))} />
      {order.status === 'done' ? <DisputeCard onOpen={(reason) => apis.rewards.openDispute(order.id, reason)} /> : null}
    </>
  );
};
