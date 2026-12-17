"use client";
import { Shell } from '../../../components/Shell';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { TextEditor } from '../../../components/TextEditor';
import { Tabs } from '../../../components/ui';
import { useStyleScope } from '../../../lib/useStyleScope';

/** White-label franchises: their own app colours and text, seen only by customers and vendors in their area. */
export default function FranchiseAppearance() {
  const scope = useStyleScope('franchise');
  return (
    <Shell area="franchise" title="Appearance">
      {scope.picker}
      {scope.blocked}
      {scope.ready ? (
        <Tabs items={[
          { key: 'colours', label: 'Colours', content: <AppearanceEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> },
          { key: 'text', label: 'Text', content: <TextEditor franchiseId={scope.franchiseId} scopeLabel={scope.label} /> },
        ]} />
      ) : null}
    </Shell>
  );
}
