"use client";
import { AppearanceTabs } from '../../../components/AppearanceTabs';
import { Shell } from '../../../components/Shell';
import { useStyleScope } from '../../../lib/useStyleScope';

/** White-label franchises: how the apps look for the customers and vendors in their area. */
export default function FranchiseAppearance() {
  const scope = useStyleScope('franchise');
  return (
    <Shell area="franchise" title="Appearance">
      {scope.picker}
      {scope.blocked}
      {scope.ready ? <AppearanceTabs key={scope.franchiseId} franchiseId={scope.franchiseId} scopeLabel={scope.label} /> : null}
    </Shell>
  );
}
