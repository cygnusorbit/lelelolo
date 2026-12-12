"use client";
import { Shell } from '../../../components/Shell';
import { AppearanceEditor } from '../../../components/AppearanceEditor';
import { TextEditor } from '../../../components/TextEditor';
import { useStyleScope } from '../../../lib/useStyleScope';

/** Master: the colours and text (size, weight, font) every customer and provider sees (white-label franchises can override theirs on Franchise appearance). */
export default function AdminAppearance() {
  const scope = useStyleScope('platform');
  return (
    <Shell area="master" title="Appearance">
      {scope.ready ? <AppearanceEditor franchiseId={null} scopeLabel={scope.label} /> : null}
      {scope.ready ? <TextEditor franchiseId={null} scopeLabel={scope.label} /> : null}
    </Shell>
  );
}
