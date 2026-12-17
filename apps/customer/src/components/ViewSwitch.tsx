import { View } from 'react-native';
import { useT } from '@lelelolo/i18n';
import { spacing } from '@lelelolo/tokens';
import { Button } from '@lelelolo/ui';
import type { ViewMode } from '../state/useRememberedView';

export const ViewSwitch = ({ mode, onChange, onOpenFilters, scopeLabel, onOpenScope }: { mode: ViewMode; onChange: (m: ViewMode) => void; onOpenFilters: () => void; scopeLabel: string; onOpenScope: () => void }) => {
  const t = useT();
  return (
  <View style={{ flexDirection: 'row', gap: spacing.sm }}>
    <View style={{ flex: 1 }}><Button label={mode === 'map' ? t('v.showGrid') : t('v.showMap')} variant="secondary" onPress={() => onChange(mode === 'map' ? 'grid' : 'map')} /></View>
    <View style={{ flex: 1 }}><Button label={t('v.filters')} variant="secondary" onPress={onOpenFilters} /></View>
    <View style={{ flex: 1 }}><Button label={scopeLabel} variant="secondary" onPress={onOpenScope} /></View>
  </View>
  );
};
