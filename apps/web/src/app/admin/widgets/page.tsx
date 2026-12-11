"use client";
import { Shell } from '../../../components/Shell';
import { WidgetEditor } from '../../../components/WidgetEditor';
import { useStyleScope } from '../../../lib/useStyleScope';

/** Master: the home-screen widgets of both apps for everyone (white-label franchises can override theirs). */
export default function AdminWidgets() {
  const scope = useStyleScope('platform');
  return (
    <Shell area="master" title="Home widgets">
      {scope.ready ? <WidgetEditor franchiseId={null} scopeLabel={scope.label} /> : null}
    </Shell>
  );
}
