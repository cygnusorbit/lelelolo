import { ReportBlockCard } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Report or block the other person on an order. They are checked again by the server; the person only sees the plain-language result. */
export const Safety = ({ otherUserId }: { otherUserId: string }) => {
  const apis = useApis();
  if (!apis) return null;
  return (
    <ReportBlockCard
      onReport={(reason) => apis.platform.reportContent('user', otherUserId, reason)}
      onBlock={() => apis.platform.blockUser(otherUserId)}
    />
  );
};
