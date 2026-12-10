import { Redirect, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, Screen, ToggleSwitch } from '@lelelolo/ui';
import { blockerText, publishBlockers, type PublishBlocker } from '@lelelolo/vendor-core';
import { useAuth } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/catalog' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', location: '/profile', offer: '/catalog', payment_method: '/catalog', schedule: '/schedule',
};
const APPROVAL_TEXT = { draft: 'Not sent for approval yet', pending: 'Waiting for approval', approved: 'Approved', rejected: 'Not approved. Update your shop and send again' } as const;

export default function MyShop() {
  const router = useRouter();
  const { status } = useAuth();
  const { state, dispatch, sync } = useVendor();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  if (status === 'signed_out') return <Redirect href="/sign-in" />;

  const blockers = publishBlockers(state);
  const canSubmit = blockers.length === 0 && (state.approval === 'draft' || state.approval === 'rejected');

  return (
    <Screen title={state.shopName.trim() || 'My shop'} scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>Beta · everything is free for now</Text>
      {status === 'unconfigured' ? (
        <View style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: sizes.borderThin, borderColor: colors.border }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>Not connected to Supabase yet, so nothing is sent online. Your shop is saved on this phone. See readme.txt to connect.</Text>
        </View>
      ) : null}

      <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <ToggleSwitch label={state.online ? 'Online: customers can find you' : 'Offline: hidden from the map'} value={state.online} onValueChange={(next) => { setProblem(null); setBusy(true); void sync.setOnline(next).then((m) => { setProblem(m); setBusy(false); }); }} />
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{APPROVAL_TEXT[state.approval]}</Text>
        {problem ?? sync.message ?? state.notice ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? sync.message ?? state.notice}</Text> : null}
        {sync.enabled ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{sync.saving ? 'Saving…' : 'Saved online'}</Text> : null}
      </View>

      {blockers.length > 0 ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>To finish</Text>
          {blockers.map((b) => <Button key={b} label={blockerText[b]} variant="secondary" onPress={() => router.push(FIX_ROUTE[b])} />)}
        </View>
      ) : null}

      {canSubmit ? <Button label={busy ? 'Sending…' : 'Send for approval'} disabled={busy} onPress={() => { setProblem(null); setBusy(true); void sync.submit().then((m) => { setProblem(m); setBusy(false); }); }} /> : null}

      <View style={{ gap: spacing.sm }}>
        <Button label="Orders" onPress={() => router.push('/orders')} />
        <Button label="Requests near me" onPress={() => router.push('/requests')} />
        <Button label="Shop profile" variant="secondary" onPress={() => router.push('/profile')} />
        <Button label="Services and products" variant="secondary" onPress={() => router.push('/catalog')} />
        <Button label="Weekly hours" variant="secondary" onPress={() => router.push('/schedule')} />
      </View>
    </Screen>
  );
}
