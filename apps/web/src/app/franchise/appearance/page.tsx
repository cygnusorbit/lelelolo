"use client";
import { Shell } from '../../../components/Shell';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { useStyleScope } from '../../../lib/useStyleScope';

/** White-label franchises: their own app colours, seen only by customers and providers in their area. */
export default function FranchiseAppearance() {
  const scope = useStyleScope('franchise');
  return (
    <Shell area="franchise" title="Appearance">
      {scope.picker}
      {scope.blocked}
      {scope.ready ? <AppearanceEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}
    </Shell>
  );
}
