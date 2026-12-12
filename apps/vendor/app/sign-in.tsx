import { Redirect } from 'expo-router';
import { legalUrl } from '@lelelolo/types';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/AuthProvider';

export default function SignIn() {
  const { status, phoneAuth } = useAuth();
  if (status === 'signed_in' || status === 'unconfigured') return <Redirect href="/" />;
  return (
    <Screen>
      <PhoneSignIn phoneAuth={phoneAuth} role="vendor" termsUrl={legalUrl(process.env.EXPO_PUBLIC_WEB_URL, 'terms')} privacyUrl={legalUrl(process.env.EXPO_PUBLIC_WEB_URL, 'privacy')} />
    </Screen>
  );
}
