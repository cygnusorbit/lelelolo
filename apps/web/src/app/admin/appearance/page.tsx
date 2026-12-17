"use client";
import { Shell } from '../../../components/Shell';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { TextEditor } from '../../../components/TextEditor';
import { Tabs } from '../../../components/ui';
import { useStyleScope } from '../../../lib/useStyleScope';

/** Master: the colours and text (size, weight, font) every customer and vendor sees (white-label franchises can override theirs on Franchise appearance). */
export default function AdminAppearance() {
  const scope = useStyleScope('platform');
  return (
    <Shell area="master" title="Appearance">
      {scope.ready ? (
        <Tabs items={[
          { key: 'colours', label: 'Colours', content: <AppearanceEditor franchiseId={null} scopeLabel={scope.label} /> },
          { key: 'text', label: 'Text', content: <TextEditor franchiseId={null} scopeLabel={scope.label} /> },
        ]} />
      ) : null}
    </Shell>
  );
}
