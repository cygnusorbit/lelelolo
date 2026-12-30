import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { teamMemberLabel, teamPhoneProblem, type ShopStaffView } from '@lelelolo/types';
import type { ApiResult } from '@lelelolo/supabase';
import { Button, Card, SectionHeader, TextField, confirmAction } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Shop staff, on the Team screen (Pro): Invite shop staff by phone number, the people who joined, and the invitations still open. They work in Kitchen / BackStore. */
export const ShopStaff = () => {
  const t = useT();
  const apis = useApis();
  const [list, setList] = useState<ShopStaffView | null>(null);
  const [phone, setPhone] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!apis) return;
    const r = await apis.store.shopStaff();
    if (r.ok) setList(r.data); else setError(r.message);
  }, [apis]);
  useFocusEffect(useCallback(() => { void load(); }, [load]));

  const run = async (job: Promise<ApiResult<null>>, done: string): Promise<boolean> => {
    setBusy(true); setError(null); setMessage(null);
    const r = await job;
    setBusy(false);
    if (r.ok) { setMessage(done); await load(); } else setError(r.message);
    return r.ok;
  };
  const phoneBad = teamPhoneProblem(phone);
  const invite = async () => { if (apis && await run(apis.store.inviteStaff(phone), t('team.inviteMade'))) setPhone(''); };
  const remove = async (staffId: string, name: string) => {
    if (apis && await confirmAction(t('staff.removeTitle'), t('staff.removeBody', { name }), t('team.remove'))) await run(apis.store.removeStaff(staffId), t('staff.removed'));
  };

  return (
    <>
      <SectionHeader title={t('staff.title')} />
      <Text style={{ ...nativeText.caption }}>{t('staff.hint')}</Text>
      <Card>
        <TextField kind="phone" label={t('staff.phoneLabel')} value={phone} onChangeText={setPhone} keyboardType="phone-pad" error={phoneBad ? t('team.phoneBad') : undefined} />
        <Text style={{ ...nativeText.caption }}>{t('staff.phoneHelp')}</Text>
        <Button label={t('staff.invite')} disabled={busy || phoneBad || phone.trim() === '' || apis === null} onPress={() => { void invite(); }} />
        {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
        {message ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.bodyMuted }}>{message}</Text> : null}
      </Card>
      {(list?.invites ?? []).map((i) => (
        <Card key={i.id}>
          <Text style={{ ...nativeText.h2 }}>{i.phone}</Text>
          <Text style={{ ...nativeText.caption }}>{t('team.expires', { date: new Date(i.expiresAt).toLocaleDateString() })}</Text>
          <Button label={t('team.cancelInvite')} variant="secondary" disabled={busy} onPress={() => { if (apis) void run(apis.store.cancelInvite(i.id), t('team.cancelled')); }} />
        </Card>
      ))}
      {list && list.staff.length === 0 ? <Text style={{ ...nativeText.bodyMuted }}>{t('staff.none')}</Text> : null}
      {(list?.staff ?? []).map((s) => (
        <Card key={s.staffId}>
          <Text style={{ ...nativeText.h2 }}>{teamMemberLabel(s)}</Text>
          <Button label={t('team.remove')} variant="secondary" disabled={busy} onPress={() => { void remove(s.staffId, teamMemberLabel(s)); }} />
        </Card>
      ))}
    </>
  );
};
