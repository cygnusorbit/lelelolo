import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Share, Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText, spacing } from '@lelelolo/tokens';
import { partnerAppTeamUrl, teamInviteLink, teamMemberLabel, teamPhoneProblem, type MyTeamView } from '@lelelolo/types';
import { Button, Card, QrCode, Screen, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
import { ShopStaff } from '../src/components/ShopStaff';
import { useApis } from '../src/state/AuthProvider';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;
/** What the QR code and the shared message carry: the website page when the web address is set (a phone camera opens it), else the app link. */
const linkFor = (token: string): string => (WEB_URL ? teamInviteLink(WEB_URL, token) : partnerAppTeamUrl(token));

/** The vendor's Team (Pro): Invite a driver by phone number or QR code, the drivers who joined, and the invitations still open. */
export default function Team() {
  const t = useT();
  const apis = useApis();
  const [team, setTeam] = useState<MyTeamView | null>(null);
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [shownToken, setShownToken] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.team.myTeam();
    if (r.ok) { setTeam(r.data); setError(null); } else { setTeam({ members: [], invites: [] }); setError(r.message); }
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  const phoneBad = teamPhoneProblem(phone);
  const invite = async () => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.team.createInvite(phone);
    setBusy(false);
    if (!r.ok) { setError(r.message); return; }
    setPhone(''); setShownToken(r.data); setMessage(t('team.inviteMade'));
    await load();
  };
  const remove = async (driverId: string, name: string) => {
    if (!apis || !(await confirmAction(t('team.removeTitle'), t('team.removeBody', { name }), t('team.remove')))) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.team.removeMember(driverId);
    setBusy(false);
    if (r.ok) { setMessage(t('team.removed')); await load(); } else setError(r.message);
  };
  const cancel = async (inviteId: string) => {
    if (!apis) return;
    setBusy(true); setError(null); setMessage(null);
    const r = await apis.team.revokeInvite(inviteId);
    setBusy(false);
    if (r.ok) { setMessage(t('team.cancelled')); setShownToken(null); await load(); } else setError(r.message);
  };

  return (
    <Screen scroll>
      <Text style={{ ...nativeText.caption }}>{t('team.hint')}</Text>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.bodyMuted }}>{message}</Text> : null}
      <Card>
        <TextField kind="phone" label={t('team.phoneLabel')} value={phone} onChangeText={setPhone} keyboardType="phone-pad" error={phoneBad ? t('team.phoneBad') : undefined} />
        <Text style={{ ...nativeText.caption }}>{t('team.phoneHelp')}</Text>
        <Button label={t('team.invite')} disabled={busy || phoneBad || apis === null} onPress={() => { void invite(); }} />
      </Card>

      <SectionHeader title={t('team.invites')} />
      {team === null ? <Text style={{ ...nativeText.bodyMuted }}>{t('common.loading')}</Text> : null}
      {team && team.invites.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('team.noInvites')}</Text> : null}
      {(team?.invites ?? []).map((i) => (
        <Card key={i.id}>
          <Text style={{ ...nativeText.h2 }}>{i.phone ?? t('team.qrInvite')}</Text>
          <Text style={{ ...nativeText.caption }}>{t('team.expires', { date: new Date(i.expiresAt).toLocaleDateString() })}</Text>
          {shownToken === i.token ? (
            <View style={{ gap: spacing.sm }}>
              <QrCode value={linkFor(i.token)} label={t('team.qrInvite')} />
              <Text style={{ ...nativeText.caption }}>{t('team.qrHelp')}</Text>
            </View>
          ) : null}
          <Button label={shownToken === i.token ? t('team.hideQr') : t('team.showQr')} variant="secondary" onPress={() => setShownToken(shownToken === i.token ? null : i.token)} />
          <Button label={t('team.share')} variant="secondary" onPress={() => { void Share.share({ message: t('team.shareMessage', { link: linkFor(i.token) }) }); }} />
          <Button label={t('team.cancelInvite')} variant="secondary" disabled={busy} onPress={() => { void cancel(i.id); }} />
        </Card>
      ))}

      <SectionHeader title={t('team.members')} />
      {team && team.members.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('team.noMembers')}</Text> : null}
      {(team?.members ?? []).map((m) => (
        <Card key={m.driverId}>
          <Text style={{ ...nativeText.h2 }}>{teamMemberLabel(m)}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{m.openJobs > 0 ? t('team.busy', { count: m.openJobs }) : t('team.free')} · {t('team.finished', { count: m.doneJobs })}</Text>
          <Button label={t('team.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(m.driverId, teamMemberLabel(m)); }} />
        </Card>
      ))}

      <ShopStaff />
    </Screen>
  );
}
