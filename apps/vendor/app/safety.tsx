import { useLocalSearchParams, useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { isUuid } from '@lelelolo/types';
import { EmptyState, SafetyCentre, Screen } from '@lelelolo/ui';
import { currentPosition } from '../src/state/device';
import { useApis, useAuth } from '../src/state/AuthProvider';

/** Safety Centre: SOS (with the emergency numbers the admin sets), emergency contacts and safety tips. Opened from an order, the SOS names that order. */
export default function Safety() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  const { order } = useLocalSearchParams<{ order?: string }>();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('safety.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} />
        : <SafetyCentre actions={apis.account} locate={currentPosition} orderId={order && isUuid(order) ? order : null} />}
    </Screen>
  );
}
