'use client';
import { NoticeSender } from '../../../components/NoticeSender';
import { Shell } from '../../../components/Shell';
import { Notice } from '../../../components/ui';
import { useSession } from '../../../lib/useSession';

/** Franchise staff: send a notice to their own franchise's customers. The Master uses Notices in the Master menu. */
export default function FranchiseNotices() {
  const session = useSession();
  const profile = session.status === 'signed_in' ? session.profile : null;
  return (
    <Shell area="franchise" title="Notices">
      {profile?.role === 'master' ? <Notice kind="info">As the Master, use Notices in the Master menu: you can choose any franchise there.</Notice> : null}
      {profile?.role === 'franchise' && profile.franchise_id ? <NoticeSender franchiseId={profile.franchise_id} scopeLabel="your franchise's customers" /> : null}
    </Shell>
  );
}
