import { useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { EmptyState, SavedPlacesPanel, Screen } from '@lelelolo/ui';
import { currentPosition } from '../src/state/device';
import { useApis, useAuth } from '../src/state/session';

/** Saved places (Home, Work and others) for quick requests. Only the person can see them. */
export default function Places() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('place.title')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : <SavedPlacesPanel actions={apis.account} locate={currentPosition} />}
    </Screen>
  );
}
