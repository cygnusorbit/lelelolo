"use client";
import { Shell } from '../../../components/Shell';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { TextEditor } from '../../../components/TextEditor';
import { useStyleScope } from '../../../lib/useStyleScope';

/** White-label franchises: their own app colours and text, seen only by customers and providers in their area. */
export default function FranchiseAppearance() {
  const scope = useStyleScope('franchise');
  return (
    <Shell area="franchise" title="Appearance">
      {scope.picker}
      {scope.blocked}
      {scope.ready ? <AppearanceEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}
      {scope.ready ? <TextEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}
    </Shell>
  );
}
