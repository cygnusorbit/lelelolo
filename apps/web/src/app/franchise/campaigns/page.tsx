'use client';
import { Campaigns } from '../../../components/Campaigns';
import { Shell } from '../../../components/Shell';

/** Franchise staff: invitation campaigns for local providers, posters, the ready-to-send queue and the sign-up funnel. */
export default function FranchiseCampaigns() {
  return (
    <Shell area="franchise" title="Invitation campaigns">
      <Campaigns master={false} />
    </Shell>
  );
}
