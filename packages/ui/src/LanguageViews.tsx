import { Linking, Platform, Text, View } from 'react-native';
import { languageName, useLocale, useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import { useAutoTranslateSetting } from './AutoTranslate';
import { LanguageToggle } from './LanguageToggle';
import { MenuGroup, MenuRow } from './HomeViews';
import { ToggleSwitch } from './ToggleSwitch';

/**
 * The Language page (Grab pattern). On iPhone the row opens the phone's own Settings page for this app, where the person picks the app language;
 * on Android, where the app does not declare its languages to the phone yet, the Thai switch stays here instead.
 * Where translation is available (the customer app) it also has the AI Translate switch, with the note that translations may not be perfect.
 */
export const LanguageSettings = () => {
  const t = useT();
  const { locale } = useLocale();
  const { available, enabled, setEnabled } = useAutoTranslateSetting();
  return (
    <View style={{ gap: spacing.lg }}>
      {Platform.OS !== 'ios' ? <LanguageToggle /> : (
        <MenuGroup>
          <MenuRow icon="globe-outline" label={t('lang.app')} detail={languageName(locale)} onPress={() => { void Linking.openSettings(); }} />
        </MenuGroup>
      )}
      {available ? (
        <View style={{ gap: spacing.xs }}>
          <ToggleSwitch label={t('lang.ai')} value={enabled} onValueChange={setEnabled} />
          <Text style={{ ...nativeText.bodyMuted }}>{t('lang.aiBody')}</Text>
          <Text style={{ ...nativeText.caption }}>{t('lang.aiWarn')}</Text>
        </View>
      ) : null}
    </View>
  );
};
