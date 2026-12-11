import { useRouter } from 'expo-router';
import { useT } from '@lelelolo/i18n';
import { Button, ReportBlockCard } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/**
 * Report or block the other person on an order (checked again by the server; the person only sees the plain-language result),
 * and the way into the Safety Centre, whose SOS then names this order.
 */
export const Safety = ({ otherUserId, orderId }: { otherUserId: string; orderId: string }) => {
  const t = useT();
  const router = useRouter();
  const apis = useApis();
  if (!apis) return null;
  return (
    <>
      <ReportBlockCard
        onReport={(reason) => apis.platform.reportContent('user', otherUserId, reason)}
        onBlock={() => apis.platform.blockUser(otherUserId)}
      />
      <Button label={t('safety.openFromOrder')} variant="secondary" onPress={() => router.push({ pathname: '/safety', params: { order: orderId } })} />
    </>
  );
};
