'use client';
import { AppWordingManager } from '../../../components/AppWordingManager';
import { Shell } from '../../../components/Shell';

/** Master: the apps' own wording in every language except English. Which languages exist is set on Languages. */
export default function AdminAppWording() {
  return (
    <Shell area="master" title="App wording">
      <AppWordingManager />
    </Shell>
  );
}
