'use client';
import { Campaigns } from '../../../components/Campaigns';
import { Shell } from '../../../components/Shell';

/** Master: any franchise's invitation campaigns, plus the platform numbers (link address, message limit, follow-up days). */
export default function AdminCampaigns() {
  return (
    <Shell area="master" title="Invitation campaigns">
      <Campaigns master />
    </Shell>
  );
}
