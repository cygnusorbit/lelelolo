import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button } from './Button';
import { confirmAction } from './confirm';

type Result = { ok: true } | { ok: false; message: string };

/**
 * Asks first, then signs out. The app passes the function (it knows how to remove its own push token); a failure shows under the button.
 * `everywhere`: the "Log out of all devices" wording (the app passes its sign-out-everywhere function).
 */
export const SignOutButton = ({ onSignOut, everywhere = false }: { onSignOut: () => Promise<Result>; everywhere?: boolean }) => {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const label = everywhere ? t('auth.signOutEverywhere') : t('auth.signOut');
  const press = async () => {
    if (busy) return;
    const asked = everywhere
      ? await confirmAction(t('auth.signOutEverywhereAsk'), t('auth.signOutEverywhereBody'), t('auth.signOutEverywhere'))
      : await confirmAction(t('auth.signOutAsk'), t('auth.signOutBody'), t('auth.signOut'));
    if (!asked) return;
    setBusy(true); setError(null);
    const r = await onSignOut();
    setBusy(false);
    if (!r.ok) setError(r.message);
  };
  return (
    <View style={{ gap: spacing.sm }}>
      <Button label={busy ? t('common.loading') : label} variant="secondary" onPress={() => { void press(); }} disabled={busy} />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{error}</Text> : null}
    </View>
  );
};
