import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { AuthProvider } from '../src/state/AuthProvider';
import { VendorProvider } from '../src/state/VendorProvider';
import { PushRegistration } from '../src/state/PushRegistration';

export default function RootLayout() {
  return (
    <AuthProvider>
      <VendorProvider>
        <PushRegistration />
        <StatusBar style="auto" />
        <Stack screenOptions={{ headerShown: true }}>
          <Stack.Screen name="index" options={{ title: 'My shop' }} />
          <Stack.Screen name="sign-in" options={{ title: 'Sign in' }} />
          <Stack.Screen name="profile" options={{ title: 'Shop profile' }} />
          <Stack.Screen name="catalog" options={{ title: 'Services and products' }} />
          <Stack.Screen name="schedule" options={{ title: 'Weekly hours' }} />
          <Stack.Screen name="orders/index" options={{ title: 'Orders' }} />
          <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
          <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
          <Stack.Screen name="requests" options={{ title: 'Requests' }} />
        </Stack>
      </VendorProvider>
    </AuthProvider>
  );
}
