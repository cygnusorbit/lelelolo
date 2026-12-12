import { usePathname } from 'expo-router';
import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { FeedbackButton } from '@lelelolo/ui';
import { useApis, useAuth, useBetaInfo } from '../state/AuthProvider';

/** The floating Beta / Feedback button on every screen, for signed-in providers. The screen it was sent from is the route, never the content. */
export const FeedbackHost = () => {
  const apis = useApis();
  const { userId } = useAuth();
  const beta = useBetaInfo();
  const pathname = usePathname();
  const actions = useMemo(() => (apis && userId ? asPlatformActions(apis.platform) : null), [apis, userId]);
  return <FeedbackButton actions={actions} screen={pathname.slice(0, 60)} beta={beta.open} />;
};
