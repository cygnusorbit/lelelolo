import { Alert, Platform } from 'react-native';
import { translate } from '@lelelolo/i18n';

/** Asks "are you sure?" for something that cannot be undone. Works on phones (Alert) and on the web (window.confirm, because Alert does nothing there). */
export const confirmAction = (title: string, message: string, confirmLabel: string): Promise<boolean> =>
  new Promise((resolve) => {
    if (Platform.OS === 'web') {
      const ask = (globalThis as { confirm?: (text: string) => boolean }).confirm;
      resolve(ask ? ask(`${title}\n${message}`) : false);
      return;
    }
    Alert.alert(
      title,
      message,
      [
        { text: translate('common.goBack'), style: 'cancel', onPress: () => resolve(false) },
        { text: confirmLabel, style: 'destructive', onPress: () => resolve(true) },
      ],
      { cancelable: true, onDismiss: () => resolve(false) },
    );
  });
