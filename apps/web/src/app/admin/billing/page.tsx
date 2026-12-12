'use client';
import { Shell } from '../../../components/Shell';
import { BillingReportCard } from '../../../components/BillingReportCard';
import { UnpaidFranchisesCard } from '../../../components/UnpaidFranchisesCard';

export default function AdminBilling() {
  return (
    <Shell area="master" title="Billing report">
      <BillingReportCard />
      <UnpaidFranchisesCard />
    </Shell>
  );
}
