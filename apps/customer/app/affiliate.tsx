import { EmptyState, AffiliatePanel, Screen } from '@lelelolo/ui';
import { useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { useApis, useAuth } from '../src/state/session';

/** Affiliate program (customer app): apply, share the code, earnings and payouts. Customers do not enter codes; providers do. */
export default function Affiliate() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('aff.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : <AffiliatePanel actions={apis.affiliate} canUseCode={false} />}
    </Screen>
  );
}
