import { useLocale } from '@lelelolo/i18n';
import { ToggleSwitch } from './ToggleSwitch';

/**
 * Thai on, English off. The label is the same in both languages on purpose, so someone who cannot read the current language can still find it.
 * Changing it also changes the language of notifications (the apps register their language again).
 */
export const LanguageToggle = () => {
  const { locale, setLocale } = useLocale();
  return <ToggleSwitch label="ภาษาไทย (Thai)" value={locale === 'th'} onValueChange={(thai) => setLocale(thai ? 'th' : 'en')} />;
};
