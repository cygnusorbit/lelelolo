import { useRouter } from 'expo-router';
import { Text } from 'react-native';
import { nativeText } from '@lelelolo/tokens';
import { NotificationList, Screen } from '@lelelolo/ui';
import { useNotifications } from '../src/state/session';

export default function Notifications() {
  const router = useRouter();
  const { items, error, markAllRead, remove } = useNotifications();
  return (
    <Screen scroll>
      {error ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error}</Text> : null}
      <NotificationList
        items={items}
        onMarkAll={() => { void markAllRead(); }}
        onDelete={(n) => { void remove(n.id); }}
        onOpen={(n) => {
          if (n.orderId) router.push({ pathname: '/orders/[id]', params: { id: n.orderId } });
          else if (n.conversationId) router.push({ pathname: '/chat/[id]', params: { id: n.conversationId } });
        }}
      />
    </Screen>
  );
}
