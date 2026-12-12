'use client';
import { Shell } from '../../../components/Shell';
import { BillingReportCard } from '../../../components/BillingReportCard';

export default function AdminBilling() {
  return (
    <Shell area="master" title="Billing report">
      <BillingReportCard />
    </Shell>
  );
}
