'use client';
import { Shell } from '../../../components/Shell';
import { SosAlerts } from '../../../components/SosAlerts';

/** Franchise staff: SOS alerts from their franchise's customers and providers. */
export default function FranchiseSafety() {
  return (
    <Shell area="franchise" title="Safety">
      <SosAlerts />
    </Shell>
  );
}
