import { useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { EmptyState, ProfileEditor, Screen } from '@lelelolo/ui';
import { AvatarPicker } from '../src/components/AvatarPicker';
import { useApis, useAuth } from '../src/state/session';

/** Edit profile: name, email and preferred payment method. The phone number is the one used to sign in. */
export default function EditProfile() {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  const { status } = useAuth();
  return (
    <Screen scroll>
      {status !== 'signed_in' || !apis ? <EmptyState title={t('acct.editProfile')} help={t('home.signInPrompt')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : <><AvatarPicker /><ProfileEditor actions={apis.account} /></>}
    </Screen>
  );
}
