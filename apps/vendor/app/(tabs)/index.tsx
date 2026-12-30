import { Redirect, useFocusEffect, useRouter } from 'expo-router';
import { setStatusBarStyle } from 'expo-status-bar';
import { useCallback, useState } from 'react';
import { ScrollView, Text, View } from 'react-native';
import { labelMap, useT } from '@lelelolo/i18n';
import { colors, luminance, radius, spacing, nativeText } from '@lelelolo/tokens';
import { VENDOR_WIDGETS, visibleWidgets } from '@lelelolo/types';
import { Button, Card, HomeHeader, HomeSheet, MenuGroup, MenuRow, SectionHeader, ToggleSwitch } from '@lelelolo/ui';
import { blockerText, publishBlockers, type PublishBlocker } from '@lelelolo/vendor-core';
import { DriverHome } from '../../src/components/DriverHome';
import { TeamJoinOffer } from '../../src/components/TeamJoinOffer';
import { VendorWidgetView } from '../../src/home/VendorWidgets';
import { useAuth, useHomeWidgets } from '../../src/state/AuthProvider';
import { useDriverMode } from '../../src/state/driverMode';
import { useVendor } from '../../src/state/VendorProvider';

const FIX_ROUTE: Readonly<Record<PublishBlocker, '/profile' | '/services' | '/schedule'>> = {
  shop_name: '/profile', category: '/profile', profile_photo: '/profile', location: '/profile', offer: '/services', payment_method: '/services', schedule: '/schedule',
};
const APPROVAL_TEXT = labelMap({ draft: 'vh.approval.draft', pending: 'vh.approval.pending', approved: 'vh.approval.approved', rejected: 'vh.approval.rejected' });

/** Vendor home (Grab driver style): shop name and the big online switch on top, what is left to set up, then the admin's widgets. */
export default function VendorHome() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const { state, sync } = useVendor();
  const driver = useDriverMode();
  const widgets = visibleWidgets(useHomeWidgets('vendor'), VENDOR_WIDGETS);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  useFocusEffect(useCallback(() => {
    setStatusBarStyle(luminance(colors.primary) < 0.5 ? 'light' : 'dark');
    return () => setStatusBarStyle('auto');
  }, []));
  if (status === 'signed_out') return <Redirect href="/sign-in" />;
  if (driver) return <DriverHome info={driver} />;

  const blockers = publishBlockers(state);
  const canSubmit = blockers.length === 0 && (state.approval === 'draft' || state.approval === 'rejected');
  const notice = problem ?? sync.message ?? state.notice;

  return (
    <ScrollView style={{ flex: 1, backgroundColor: colors.primary }} contentContainerStyle={{ flexGrow: 1, backgroundColor: colors.background }}>
      <HomeHeader greeting={state.shopName.trim() || t('vh.myShop')}>
        <View style={{ backgroundColor: colors.background, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm }}>
          <ToggleSwitch label={state.online ? t('vh.online') : t('vh.offline')} value={state.online} disabled={busy} onValueChange={(next) => { setProblem(null); setBusy(true); void sync.setOnline(next).then((m) => { setProblem(m); setBusy(false); }); }} />
          <Text style={{ ...nativeText.caption }}>{APPROVAL_TEXT[state.approval]}</Text>
          {notice ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{notice}</Text> : null}
          {sync.enabled ? <Text style={{ ...nativeText.caption }}>{sync.saving ? t('vh.saving') : t('vh.saved')}</Text> : null}
        </View>
      </HomeHeader>
      <HomeSheet>
        {status === 'unconfigured' ? <Card><Text style={{ ...nativeText.body }}>{t('vh.unconfigured')}</Text></Card> : null}
        {status === 'signed_in' ? <TeamJoinOffer /> : null}
        {blockers.length > 0 ? (
          <View style={{ gap: spacing.md }}>
            <SectionHeader title={t('vh.toFinish')} />
            <MenuGroup>
              {blockers.map((b) => <MenuRow key={b} icon="alert-circle-outline" label={blockerText[b]} onPress={() => router.push(FIX_ROUTE[b])} />)}
            </MenuGroup>
          </View>
        ) : null}
        {state.approval !== 'approved' && status === 'signed_in' ? <MenuGroup><MenuRow icon="pricetag-outline" label={t('aff.code.title')} onPress={() => router.push('/affiliate')} /></MenuGroup> : null}
        {canSubmit ? <Button label={busy ? t('common.sending') : t('vh.sendApproval')} disabled={busy} onPress={() => { setProblem(null); setBusy(true); void sync.submit().then((m) => { setProblem(m); setBusy(false); }); }} /> : null}
        {widgets.map((w) => <VendorWidgetView key={w} kind={w} online={state.online} />)}
        <Text style={{ ...nativeText.caption }}>{t('vh.beta')}</Text>
      </HomeSheet>
    </ScrollView>
  );
}
