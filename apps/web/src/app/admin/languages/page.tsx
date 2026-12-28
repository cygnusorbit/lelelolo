'use client';
import { LanguagesManager } from '../../../components/LanguagesManager';
import { Shell } from '../../../components/Shell';

/** Master: add a language, switch it on or off, set its order. Which Country offers it is set on Country settings. */
export default function AdminLanguages() {
  return (
    <Shell area="master" title="Languages">
      <LanguagesManager />
    </Shell>
  );
}
