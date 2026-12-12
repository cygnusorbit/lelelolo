import { LanguageSettings, Screen } from '@lelelolo/ui';

/** Language: the app language (opens the phone's Settings on iPhone). */
export default function Language() {
  return (
    <Screen scroll>
      <LanguageSettings />
    </Screen>
  );
}
