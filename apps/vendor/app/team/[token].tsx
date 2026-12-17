import { useEffect, useState } from 'react';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { TEAM_INVITE_TOKEN } from '@lelelolo/types';
import { EmptyState, Screen } from '@lelelolo/ui';
import { useApis, useAuth } from '../../src/state/AuthProvider';
import { savePendingTeamInvite } from '../../src/state/pendingTeamInvite';

/** Opened from a Team invitation link or QR code (lelelolo-partner://team/<code>). The code is remembered; the person signs in and taps Join Team on Home. */
export default function TeamInviteLink() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { token } = useLocalSearchParams<{ token?: string }>();
  const [saved, setSaved] = useState<boolean | null>(null);
  const [shop, setShop] = useState<string | null>(null);
  useEffect(() => {
    if (!token || !TEAM_INVITE_TOKEN.test(token)) { setSaved(false); return; }
    void savePendingTeamInvite(token).then(setSaved).catch(() => setSaved(false));
    if (apis) void apis.team.preview(token).then((r) => { if (r.ok && r.data !== null && r.data.trim() !== '') setShop(r.data); });
  }, [token, apis]);
  const signedIn = status === 'signed_in';
  return (
    <Screen>
      {saved === false
        ? <EmptyState title={t('invite.partner.badTitle')} help={t('invite.partner.badHelp')} actionLabel={t('invite.partner.home')} onAction={() => router.replace('/')} />
        : <EmptyState
            title={t('team.link.title')}
            help={shop !== null ? t('team.link.helpShop', { shop }) : t('team.link.help')}
            actionLabel={t(signedIn ? 'invite.partner.home' : 'common.signIn')}
            onAction={() => router.replace(signedIn ? '/' : '/sign-in')}
          />}
    </Screen>
  );
}
