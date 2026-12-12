import { useEffect, useRef } from 'react';
import { AppState } from 'react-native';
import { analytics } from './analytics';
import { useApis, useAuth } from './AuthProvider';
import { clearPendingInvite, countInviteTry, loadPendingInvite, MAX_INVITE_TRIES } from './pendingInvite';

/**
 * Claims an invitation the provider opened from a link. It tries when the provider is signed in and each time the app comes back to the
 * front (the provider may need to finish their shop first, which is when the database first accepts the claim). Nothing is shown.
 */
export const InviteClaimer = () => {
  const apis = useApis();
  const { status } = useAuth();
  const busy = useRef(false);
  useEffect(() => {
    if (status !== 'signed_in' || !apis) return undefined;
    const attempt = async () => {
      if (busy.current) return;
      busy.current = true;
      try {
        const pending = await loadPendingInvite();
        if (!pending) return;
        const result = await apis.campaigns.claimInvite(pending.token);
        if (result.ok) analytics.track('invite_accepted', { app: 'vendor' });
        if (result.ok || pending.tries + 1 >= MAX_INVITE_TRIES) await clearPendingInvite();
        else await countInviteTry(pending);
      } finally {
        busy.current = false;
      }
    };
    void attempt();
    const sub = AppState.addEventListener('change', (s) => { if (s === 'active') void attempt(); });
    return () => sub.remove();
  }, [status, apis]);
  return null;
};
