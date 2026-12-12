'use client';
import { Shell } from '../../../components/Shell';
import { FranchiseBillingCard } from '../../../components/FranchiseBillingCard';

export default function FranchiseBilling() {
  return (
    <Shell area="franchise" title="Plan and billing">
      <FranchiseBillingCard />
    </Shell>
  );
}
