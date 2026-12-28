'use client';
import { Shell } from '../../../components/Shell';
import { TranslationServiceManager } from '../../../components/TranslationServiceManager';

/** Master: which service translates the apps' wording and messages (Claude or OpenAI) and its key. The key is saved encrypted and only the server reads it. */
export default function AdminTranslationService() {
  return (
    <Shell area="master" title="Translation service">
      <TranslationServiceManager />
    </Shell>
  );
}
