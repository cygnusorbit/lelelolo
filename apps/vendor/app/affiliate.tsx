import { EmptyState, AffiliatePanel, Screen } from '@lelelolo/ui';
import { useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { useApis, useAuth } from '../src/state/AuthProvider';
import { useVendor } from '../src/state/VendorProvider';

/** Affiliate program (provider app): a provider whose shop is not approved yet can enter the code they were given; any provider can become an affiliate. */
export default function Affiliate() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { state } = useVendor();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('aff.title')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : <AffiliatePanel actions={apis.affiliate} canUseCode={state.approval !== 'approved'} />}
    </Screen>
  );
}
