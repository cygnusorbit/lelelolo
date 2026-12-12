import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Location from 'expo-location';
import * as Notifications from 'expo-notifications';
import { legalUrl } from '@lelelolo/types';
import { useOnboardingGate } from '@lelelolo/supabase';
import { OnboardingFlow } from '@lelelolo/ui';
import { analytics } from '../state/analytics';
import { useApis, useAuth } from '../state/AuthProvider';

const WEB_URL = process.env.EXPO_PUBLIC_WEB_URL;
const askLocation = async (): Promise<boolean> => (await Location.requestForegroundPermissionsAsync()).status === 'granted';
const askNotifications = async (): Promise<boolean> => (await Notifications.requestPermissionsAsync()).granted;

/** The first-run flow (language, location, notifications, terms). Shows once per phone, on top of everything, then never again. */
export const OnboardingGate = () => {
  const apis = useApis();
  const auth = useAuth();
  const { show, finish } = useOnboardingGate({ storage: AsyncStorage, analytics, app: 'vendor', platform: apis ? apis.platform : null, signedIn: auth.status === 'signed_in' });
  if (!show) return null;
  return <OnboardingFlow askLocation={askLocation} askNotifications={askNotifications} termsUrl={legalUrl(WEB_URL, 'terms')} privacyUrl={legalUrl(WEB_URL, 'privacy')} onFinish={finish} />;
};
