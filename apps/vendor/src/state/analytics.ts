import AsyncStorage from '@react-native-async-storage/async-storage';
import { createAnalytics, randomDistinctId } from '@lelelolo/supabase';

const ID_KEY = 'lelelolo.analytics.id';
let distinctId = randomDistinctId();
// A random id kept on this phone only, so one phone's events group together. It is not linked to the account.
void AsyncStorage.getItem(ID_KEY).then((saved) => { if (saved) distinctId = saved; else return AsyncStorage.setItem(ID_KEY, distinctId); return undefined; }).catch(() => undefined);

/** Anonymous usage counts. Does nothing until EXPO_PUBLIC_POSTHOG_KEY is set and the person has agreed. Expo inlines EXPO_PUBLIC_* only when written out in full like this. */
export const analytics = createAnalytics({
  key: process.env.EXPO_PUBLIC_POSTHOG_KEY,
  host: process.env.EXPO_PUBLIC_POSTHOG_HOST || 'https://eu.i.posthog.com',
  distinctId: () => distinctId,
  send: (url, body) => fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body }),
});
