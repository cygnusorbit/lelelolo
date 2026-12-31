import { useState } from 'react';
import { Linking, Text } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { nativeText } from '@lelelolo/tokens';
import { DRIVER_APP_URL } from '@lelelolo/types';
import { Button, Card, Screen } from '@lelelolo/ui';

/** Home of the vendor app for someone who signed in with a driver's phone number: their jobs are in the Driver app. */
export const DriverAppNotice = () => {
  const t = useT();
  const [missing, setMissing] = useState(false);
  return (
    <Screen scroll safeTop>
      <Card>
        <Text accessibilityRole="header" style={{ ...nativeText.h2 }}>{t('driver.useApp')}</Text>
        <Text style={{ ...nativeText.bodyMuted }}>{t('driver.useAppHelp')}</Text>
        <Button label={t('driver.openApp')} onPress={() => { setMissing(false); Linking.openURL(DRIVER_APP_URL).catch(() => setMissing(true)); }} />
        {missing ? <Text accessibilityLiveRegion="polite" style={{ ...nativeText.error }}>{t('driver.appMissing')}</Text> : null}
      </Card>
    </Screen>
  );
};
