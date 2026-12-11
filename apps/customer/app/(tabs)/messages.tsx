import { useFocusEffect, useRouter } from 'expo-router';
import { useCallback } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import { EmptyState, InboxList, Screen } from '@lelelolo/ui';
import { useAuth, useInbox } from '../../src/state/session';

/** Messages tab: every chat with a provider, newest first, unread ones in bold. Reloads each time the tab comes into view. */
export default function Messages() {
  const router = useRouter();
  const t = useT();
  const { status } = useAuth();
  const { items, error, reload, configured } = useInbox();
  useFocusEffect(useCallback(() => { void reload(); }, [reload]));
  return (
    <Screen scroll>
      {!configured ? <EmptyState title={t('orders.notConnected')} /> : null}
      {configured && status === 'signed_out' ? <EmptyState title={t('msg.signIn')} actionLabel={t('common.signIn')} onAction={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {configured && status === 'signed_in' ? (
        <InboxList items={items} emptyTitle={t('msg.empty')} emptyHelp={t('msg.emptyHelpCustomer')} onOpen={(id) => router.push({ pathname: '/chat/[id]', params: { id } })} />
      ) : null}
    </Screen>
  );
}
