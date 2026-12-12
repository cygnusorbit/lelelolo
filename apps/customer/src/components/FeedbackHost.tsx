import { usePathname } from 'expo-router';
import { useMemo } from 'react';
import { asPlatformActions } from '@lelelolo/supabase';
import { FeedbackButton } from '@lelelolo/ui';
import { useApis, useAuth, useBetaInfo } from '../state/session';

/** The floating Beta / Feedback button on every screen, for signed-in people. The screen it was sent from is the route, never the content. */
export const FeedbackHost = () => {
  const apis = useApis();
  const { status } = useAuth();
  const beta = useBetaInfo();
  const pathname = usePathname();
  const actions = useMemo(() => (apis && status === 'signed_in' ? asPlatformActions(apis.platform) : null), [apis, status]);
  return <FeedbackButton actions={actions} screen={pathname.slice(0, 60)} beta={beta.open} />;
};
