import { useRouter } from 'expo-router';
import { useEffect } from 'react';
import { legalUrl } from '@lelelolo/types';
import { PhoneSignIn, Screen } from '@lelelolo/ui';
import { useAuth } from '../src/state/session';

export default function SignIn() {
  const router = useRouter();
  const { status, phoneAuth } = useAuth();
  useEffect(() => {
    if (status === 'signed_in') router.canGoBack() ? router.back() : router.replace('/');
  }, [status, router]);
  return (
    <Screen>
      <PhoneSignIn phoneAuth={phoneAuth} role="customer" termsUrl={legalUrl(process.env.EXPO_PUBLIC_WEB_URL, 'terms')} privacyUrl={legalUrl(process.env.EXPO_PUBLIC_WEB_URL, 'privacy')} />
    </Screen>
  );
}
