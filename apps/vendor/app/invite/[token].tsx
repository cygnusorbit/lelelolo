import { useEffect, useState } from 'react';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { INVITE_TOKEN } from '@lelelolo/types';
import { EmptyState, Screen } from '@lelelolo/ui';
import { useAuth } from '../../src/state/AuthProvider';
import { savePendingInvite } from '../../src/state/pendingInvite';

/** Opened from an invitation link or a poster QR code (lelelolo-partner://invite/<code>). The invitation is remembered and claimed after sign-in. */
export default function Invite() {
  const t = useT();
  const router = useRouter();
  const { status } = useAuth();
  const { token } = useLocalSearchParams<{ token?: string }>();
  const [saved, setSaved] = useState<boolean | null>(null);
  useEffect(() => {
    if (!token || !INVITE_TOKEN.test(token)) { setSaved(false); return; }
    void savePendingInvite(token).then(setSaved).catch(() => setSaved(false));
  }, [token]);
  const signedIn = status === 'signed_in';
  return (
    <Screen>
      {saved === false
        ? <EmptyState title={t('invite.partner.badTitle')} help={t('invite.partner.badHelp')} actionLabel={t('invite.partner.home')} onAction={() => router.replace('/')} />
        : <EmptyState
            title={t('invite.partner.title')}
            help={t(signedIn ? 'invite.partner.signedIn' : 'invite.partner.signIn')}
            actionLabel={t(signedIn ? 'invite.partner.home' : 'common.signIn')}
            onAction={() => router.replace(signedIn ? '/' : '/sign-in')}
          />}
    </Screen>
  );
}
