import 'react-native-url-polyfill/auto';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createSessionKit } from '@lelelolo/supabase';

export type { AuthStatus } from '@lelelolo/supabase';

// Expo inlines EXPO_PUBLIC_* only when written out in full like this.
const kit = createSessionKit(
  { EXPO_PUBLIC_SUPABASE_URL: process.env.EXPO_PUBLIC_SUPABASE_URL, EXPO_PUBLIC_SUPABASE_ANON_KEY: process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY },
  AsyncStorage,
);
export const { client, useInbox, useHomeWidgets, AuthProvider, useAuth, useApis, useOrders, useOrderDetail, useChat, useBetaInfo, useRequest, useOpenRequests, useVendorLocation, useOrderPhotos, useOrderAddress, useCategories, useShopReviews, useNotifications } = kit;
