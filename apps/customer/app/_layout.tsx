import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { AuthProvider } from '../src/state/session';
import { PushRegistration } from '../src/state/PushRegistration';

export default function RootLayout() {
  return (
    <AuthProvider>
      <PushRegistration />
      <StatusBar style="auto" />
      <Stack screenOptions={{ headerShown: true }}>
        <Stack.Screen name="index" options={{ headerShown: false, title: 'Look Around' }} />
        <Stack.Screen name="sign-in" options={{ title: 'Sign in' }} />
        <Stack.Screen name="order/[vendorId]" options={{ title: 'Order' }} />
        <Stack.Screen name="orders/index" options={{ title: 'My orders' }} />
        <Stack.Screen name="orders/[id]" options={{ title: 'Order' }} />
        <Stack.Screen name="chat/[id]" options={{ title: 'Chat' }} />
        <Stack.Screen name="request/new" options={{ title: 'Request now' }} />
        <Stack.Screen name="request/[id]" options={{ title: 'Request' }} />
        <Stack.Screen name="requests/index" options={{ title: 'My requests' }} />
      </Stack>
    </AuthProvider>
  );
}
