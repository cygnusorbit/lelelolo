import { Redirect } from 'expo-router';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/AuthProvider';

export default function SignIn() {
  const { status, phoneAuth } = useAuth();
  if (status === 'signed_in' || status === 'unconfigured') return <Redirect href="/" />;
  return (
    <Screen title="Sign in">
      <PhoneSignIn phoneAuth={phoneAuth} role="vendor" />
    </Screen>
  );
}
