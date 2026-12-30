import { useState } from 'react';
import { Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import type { ShopInviteView } from '@lelelolo/types';
import { Button, Card, EmptyState, Screen } from '@lelelolo/ui';
import { useApis } from '../state/AuthProvider';

/** Someone who signed in and works for no shop yet: the shops that invited this phone number, each with Join shop. Nothing is joined without that tap. */
export const JoinShop = ({ invites, error: loadError, reload }: { invites: readonly ShopInviteView[]; error: string | null; reload: () => Promise<void> }) => {
  const t = useT();
  const apis = useApis();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const join = async (id: string) => {
    if (!apis) return;
    setBusy(true); setError(null);
    const r = await apis.store.join(id);
    if (!r.ok) setError(r.message);
    await reload();
    setBusy(false);
  };
  return (
    <Screen scroll>
      {invites.map((i) => (
        <Card key={i.id}>
          <Text style={{ ...nativeText.h2 }}>{t('store.joinTitle', { shop: i.shopName })}</Text>
          <Text style={{ ...nativeText.bodyMuted }}>{t('store.joinHelp')}</Text>
          <Button label={t('store.join')} disabled={busy} onPress={() => { void join(i.id); }} />
        </Card>
      ))}
      {invites.length === 0 ? <EmptyState title={t('store.noShop')} help={t('store.noShopHelp')} /> : null}
      {error ?? loadError ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{error ?? loadError}</Text> : null}
    </Screen>
  );
};
