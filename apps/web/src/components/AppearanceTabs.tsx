'use client';
import { AppearanceEditor } from './AppearanceEditor';
import { BoxesPanel, HomeButtonsPanel, LookColoursPanel, PicturesPanel, useLookDraft } from './LookEditor';
import { TextEditor } from './TextEditor';
import { Notice, Stack, Tabs } from './ui';
import { WidgetEditor } from './WidgetEditor';

/** Appearance, for the platform, one Country (Master) or one white-label franchise: Home sections, Pictures and icons, Colours, Text and Boxes. */
export const AppearanceTabs = ({ franchiseId, countryId = null, scopeLabel }: { franchiseId: string | null; countryId?: string | null; scopeLabel: string }) => {
  const look = useLookDraft(franchiseId, countryId, scopeLabel);
  const everyone = (what: string) => <Notice kind="info">{what} are the same in every country. Choose Everyone above to change them.</Notice>;
  return (
    <Tabs items={[
      { key: 'sections', label: 'Home sections', content: <Stack>{countryId ? everyone('Home sections') : <WidgetEditor franchiseId={franchiseId} scopeLabel={scopeLabel} />}<HomeButtonsPanel look={look} /></Stack> },
      { key: 'pictures', label: 'Pictures and icons', content: <PicturesPanel look={look} /> },
      { key: 'colours', label: 'Colours', content: <Stack><AppearanceEditor franchiseId={franchiseId} countryId={countryId} scopeLabel={scopeLabel} /><LookColoursPanel look={look} /></Stack> },
      { key: 'text', label: 'Text', content: countryId ? everyone('Text settings') : <TextEditor franchiseId={franchiseId} scopeLabel={scopeLabel} /> },
      { key: 'boxes', label: 'Boxes', content: <BoxesPanel look={look} /> },
    ]} />
  );
};
