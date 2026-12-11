import type { OrderView } from '@lelelolo/types';
import { CancelReasonNote, CompletionCard, DisputeCard, PaymentCard } from '@lelelolo/ui';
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
      {order.status === 'done' ? <DisputeCard onOpen={(reason) => apis.rewards.openDispute(order.id, reason)} /> : null}
    </>
  );
};
