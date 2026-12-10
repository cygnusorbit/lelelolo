import { useRouter } from 'expo-router';
import { useEffect } from 'react';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/session';

export default function SignIn() {
  const router = useRouter();
  const { status, phoneAuth } = useAuth();
  useEffect(() => {
    if (status === 'signed_in') router.canGoBack() ? router.back() : router.replace('/');
  }, [status, router]);
  return (
    <Screen title="Sign in">
      <PhoneSignIn phoneAuth={phoneAuth} role="customer" />
    </Screen>
  );
}
