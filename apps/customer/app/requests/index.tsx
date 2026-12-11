import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { requestStatusText } from '@lelelolo/types';
import { Button, RequestListItem, Screen } from '@lelelolo/ui';
import { useAuth, useCategories, useMyRequests } from '../../src/state/session';

const CLOCK_MS = 15_000;

/** Every request I sent with Request now, newest first. Tap one to see its offers or the order it became. */
export default function MyRequests() {
  const router = useRouter();
  const { status } = useAuth();
  const { categories } = useCategories();
  const { requests, error, reload, configured } = useMyRequests();
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), CLOCK_MS);
    return () => clearInterval(t);
  }, []);
  const nameOf = (categoryId: string): string => categories.find((c) => c.id === categoryId)?.name ?? 'Request';

  return (
    <Screen scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so there are no requests to show. See readme.txt to connect.</Text> : null}
      {configured && status === 'signed_out' ? <Button label="Sign in to see your requests" onPress={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {requests && requests.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>You have not sent a request yet.</Text> : null}
      <View style={{ gap: spacing.md }}>
        {requests ? requests.map((r) => (
          <RequestListItem key={r.id} request={r} title={nameOf(r.categoryId)} statusText={requestStatusText(r, nowMs)} onPress={() => router.push({ pathname: '/request/[id]', params: { id: r.id } })} />
        )) : null}
      </View>
      {configured ? <Button label="Refresh" variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
