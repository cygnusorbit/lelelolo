import { Redirect, useRouter } from 'expo-router';
import { useState } from 'react';
import { Text, View } from 'react-native';
import { labelMap, useT } from '@lelelolo/i18n';
import { colors, fontSizes, radius, sizes, spacing } from '@lelelolo/tokens';
import { Button, Screen, ToggleSwitch } from '@lelelolo/ui';
import { blockerText, publishBlockers, type PublishBlocker } from '@lelelolo/vendor-core';
import { useAuth } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/catalog' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', location: '/profile', offer: '/catalog', payment_method: '/catalog', schedule: '/schedule',
};
const APPROVAL_TEXT = labelMap({ draft: 'vh.approval.draft', pending: 'vh.approval.pending', approved: 'vh.approval.approved', rejected: 'vh.approval.rejected' });

export default function MyShop() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const { state, dispatch, sync } = useVendor();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  if (status === 'signed_out') return <Redirect href="/sign-in" />;

  const blockers = publishBlockers(state);
  const canSubmit = blockers.length === 0 && (state.approval === 'draft' || state.approval === 'rejected');

  return (
    <Screen title={state.shopName.trim() || t('vh.myShop')} scroll>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{t('vh.beta')}</Text>
      {status === 'unconfigured' ? (
        <View style={{ backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.md, borderWidth: sizes.borderThin, borderColor: colors.border }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{t('vh.unconfigured')}</Text>
        </View>
      ) : null}

      <View style={{ backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, borderWidth: sizes.borderThin, borderColor: colors.border }}>
        <ToggleSwitch label={state.online ? t('vh.online') : t('vh.offline')} value={state.online} onValueChange={(next) => { setProblem(null); setBusy(true); void sync.setOnline(next).then((m) => { setProblem(m); setBusy(false); }); }} />
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{APPROVAL_TEXT[state.approval]}</Text>
        {problem ?? sync.message ?? state.notice ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{problem ?? sync.message ?? state.notice}</Text> : null}
        {sync.enabled ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{sync.saving ? t('vh.saving') : t('vh.saved')}</Text> : null}
      </View>

      {blockers.length > 0 ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ color: colors.text, fontSize: fontSizes.title, fontWeight: '700' }}>{t('vh.toFinish')}</Text>
          {blockers.map((b) => <Button key={b} label={blockerText[b]} variant="secondary" onPress={() => router.push(FIX_ROUTE[b])} />)}
        </View>
      ) : null}

      {canSubmit ? <Button label={busy ? t('common.sending') : t('vh.sendApproval')} disabled={busy} onPress={() => { setProblem(null); setBusy(true); void sync.submit().then((m) => { setProblem(m); setBusy(false); }); }} /> : null}

      <View style={{ gap: spacing.sm }}>
        <Button label={t('vh.orders')} onPress={() => router.push('/orders')} />
        <Button label={t('vh.requestsNear')} onPress={() => router.push('/requests')} />
        <Button label={t('review.title')} onPress={() => router.push('/reviews')} />
        <Button label={t('plat.notifications')} variant="secondary" onPress={() => router.push('/notifications')} />
        <Button label={t('plat.settings')} variant="secondary" onPress={() => router.push('/settings')} />
        <Button label={t('vh.shopProfile')} variant="secondary" onPress={() => router.push('/profile')} />
        <Button label={t('shop.front.title')} variant="secondary" onPress={() => router.push('/shopfront')} />
        <Button label={t('rewards.title')} variant="secondary" onPress={() => router.push('/rewards')} />
        <Button label={t('vh.services')} variant="secondary" onPress={() => router.push('/catalog')} />
        <Button label={t('vh.hours')} variant="secondary" onPress={() => router.push('/schedule')} />
      </View>
    </Screen>
  );
}
