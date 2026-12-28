import { Linking, Platform, Text, View } from 'react-native';
import { isLocale, languageName, useLanguage, useLocale, useT } from '@lelelolo/i18n';
import { spacing, nativeText } from '@lelelolo/tokens';
import type { LanguageOption } from '@lelelolo/types';
import { useAutoTranslateSetting } from './AutoTranslate';
import { Chip } from './Chip';
import { LanguageToggle } from './LanguageToggle';
import { MenuGroup, MenuRow } from './HomeViews';
import { ToggleSwitch } from './ToggleSwitch';

/**
 * The Language page (Grab pattern). On iPhone the row opens the phone's own Settings page for this app, where the person picks the app language.
 * Below it, the languages the person's Country offers (from the Languages page of the website) as chips: a language that has no app wording yet shows the app in English,
 * while Promos and Notices follow the choice. When the list is not there (no connection), Android keeps the Thai switch.
 * Where translation is available (the customer app) it also has the AI Translate switch, with the note that translations may not be perfect.
 */
export const LanguageSettings = ({ languages = null }: { languages?: readonly LanguageOption[] | null }) => {
  const t = useT();
  const { locale } = useLocale();
  const { language, setLanguage } = useLanguage();
  const { available, enabled, setEnabled } = useAutoTranslateSetting();
  const list = languages && languages.length > 1 ? languages : null;
  return (
    <View style={{ gap: spacing.lg }}>
      {Platform.OS === 'ios' ? (
        <MenuGroup>
          <MenuRow icon="globe-outline" label={t('lang.app')} detail={languageName(locale)} onPress={() => { void Linking.openSettings(); }} />
        </MenuGroup>
      ) : list ? null : <LanguageToggle />}
      {list ? (
        <View style={{ gap: spacing.sm }}>
          <Text style={{ ...nativeText.label }}>{t('lang.pick')}</Text>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }}>
            {list.map((l) => <Chip key={l.code} label={l.nativeName} selected={l.code === language} onPress={() => setLanguage(l.code)} />)}
          </View>
          {isLocale(language) ? null : <Text style={{ ...nativeText.caption }}>{t('lang.englishNote')}</Text>}
        </View>
      ) : null}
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
