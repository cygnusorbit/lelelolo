import { useState } from 'react';
import { Text, View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button } from './Button';
import { confirmAction } from './confirm';

type Result = { ok: true } | { ok: false; message: string };

/** Asks first, then signs out. The app passes the function (it knows how to remove its own push token); a failure shows under the button. */
export const SignOutButton = ({ onSignOut }: { onSignOut: () => Promise<Result> }) => {
  const t = useT();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const press = async () => {
    if (busy || !(await confirmAction(t('auth.signOutAsk'), t('auth.signOutBody'), t('auth.signOut')))) return;
    setBusy(true); setError(null);
    const r = await onSignOut();
    setBusy(false);
    if (!r.ok) setError(r.message);
  };
  return (
    <View style={{ gap: spacing.sm }}>
      <Button label={busy ? t('common.loading') : t('auth.signOut')} variant="secondary" onPress={() => { void press(); }} disabled={busy} />
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.caption }}>{error}</Text> : null}
    </View>
  );
};
