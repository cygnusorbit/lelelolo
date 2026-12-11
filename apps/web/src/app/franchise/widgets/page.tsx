"use client";
import { Shell } from '../../../components/Shell';
import { WidgetEditor } from '../../../components/WidgetEditor';
import { useStyleScope } from '../../../lib/useStyleScope';

/** White-label franchises: their own home-screen widgets for both apps. */
export default function FranchiseWidgets() {
  const scope = useStyleScope('franchise');
  return (
    <Shell area="franchise" title="Home widgets">
      {scope.picker}
      {scope.blocked}
      {scope.ready ? <WidgetEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}
    </Shell>
  );
}
