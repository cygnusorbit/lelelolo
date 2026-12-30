import { useEffect, useState } from 'react';
import { LanguageSettings, Screen } from '@lelelolo/ui';
import type { LanguageOption } from '@lelelolo/types';
import { useApis } from '../src/state/AuthProvider';

/** Language: the app language (opens the phone's Settings on iPhone) and the list of languages the person's Country offers. */
export default function Language() {
  const apis = useApis();
  const [languages, setLanguages] = useState<LanguageOption[] | null>(null);
  useEffect(() => {
    if (!apis) return;
    let alive = true;
    void apis.appearance.myLanguages().then((r) => { if (alive && r.ok) setLanguages(r.data); });
    return () => { alive = false; };
  }, [apis]);
  return (
    <Screen scroll>
      <LanguageSettings languages={languages} />
    </Screen>
  );
}
