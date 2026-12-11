import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { requestStatusText } from '@lelelolo/types';
import { Button, RequestListItem, Screen } from '@lelelolo/ui';
import { useAuth, useCategories, useMyRequests } from '../../src/state/session';

const CLOCK_MS = 15_000;

/** Every request I sent with Request now, newest first. Tap one to see its offers or the order it became. */
export default function MyRequests() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const { categories } = useCategories();
  const { requests, error, reload, configured } = useMyRequests();
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), CLOCK_MS);
    return () => clearInterval(t);
  }, []);
  const nameOf = (categoryId: string): string => categories.find((c) => c.id === categoryId)?.name ?? t('c.reqs.request');

  return (
    <Screen scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.reqs.notConnected')}</Text> : null}
      {configured && status === 'signed_out' ? <Button label={t('c.reqs.signInToSee')} onPress={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {requests && requests.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{t('c.reqs.empty')}</Text> : null}
      <View style={{ gap: spacing.md }}>
        {requests ? requests.map((r) => (
          <RequestListItem key={r.id} request={r} title={nameOf(r.categoryId)} statusText={requestStatusText(r, nowMs)} onPress={() => router.push({ pathname: '/request/[id]', params: { id: r.id } })} />
        )) : null}
      </View>
      {configured ? <Button label={t('common.refresh')} variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
