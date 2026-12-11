import { useRouter } from 'expo-router';
import { Text } from 'react-native';
import { colors, fontSizes } from '@lelelolo/tokens';
import { NotificationList, Screen } from '@lelelolo/ui';
import { useNotifications } from '../src/state/AuthProvider';

export default function Notifications() {
  const router = useRouter();
  const { items, error, markAllRead } = useNotifications();
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      <NotificationList
        items={items}
        onMarkAll={() => { void markAllRead(); }}
        onOpen={(n) => {
          if (n.orderId) router.push({ pathname: '/orders/[id]', params: { id: n.orderId } });
          else if (n.conversationId) router.push({ pathname: '/chat/[id]', params: { id: n.conversationId } });
        }}
      />
    </Screen>
  );
}
