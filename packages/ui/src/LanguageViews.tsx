import { Linking, Platform } from 'react-native';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import { LanguageToggle } from './LanguageToggle';
import { MenuGroup, MenuRow } from './HomeViews';

/**
 * The Language page (Grab pattern). On iPhone the row opens the phone's own Settings page for this app, where the person picks the app language;
 * on Android, where the app does not declare its languages to the phone yet, the Thai switch stays here instead.
 */
export const LanguageSettings = () => {
  const t = useT();
  const { locale } = useLocale();
  if (Platform.OS !== 'ios') return <LanguageToggle />;
  return (
    <MenuGroup>
      <MenuRow icon="globe-outline" label={t('lang.app')} detail={languageName(locale)} onPress={() => { void Linking.openSettings(); }} />
    </MenuGroup>
  );
};
