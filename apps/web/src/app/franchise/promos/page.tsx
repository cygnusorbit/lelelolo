'use client';
import { PromoEditor } from '../../../components/PromoEditor';
import { Shell } from '../../../components/Shell';
import { Notice } from '../../../components/ui';
import { useSession } from '../../../lib/useSession';

/** Franchise staff: promo cards only their franchise's customers see. The Master uses Master: Promos (it can pick any franchise there). */
export default function FranchisePromos() {
  const session = useSession();
  const profile = session.status === 'signed_in' ? session.profile : null;
  return (
    <Shell area="franchise" title="Promos">
      {profile?.role === 'master' ? <Notice kind="info">As the Master, use Promos in the Master menu: you can choose any franchise there.</Notice> : null}
      {profile?.role === 'franchise' && profile.franchise_id ? <PromoEditor franchiseId={profile.franchise_id} scopeLabel="your franchise" /> : null}
    </Shell>
  );
}
