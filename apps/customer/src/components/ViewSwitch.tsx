import { View } from 'react-native';
import { spacing } from '@lelelolo/tokens';
import { Button } from '@lelelolo/ui';
import type { ViewMode } from '../state/useRememberedView';

export const ViewSwitch = ({ mode, onChange, onOpenFilters }: { mode: ViewMode; onChange: (m: ViewMode) => void; onOpenFilters: () => void }) => (
  <View style={{ flexDirection: 'row', gap: spacing.sm }}>
    <View style={{ flex: 1 }}><Button label={mode === 'map' ? 'Show grid' : 'Show map'} variant="secondary" onPress={() => onChange(mode === 'map' ? 'grid' : 'map')} /></View>
    <View style={{ flex: 1 }}><Button label="Filters" variant="secondary" onPress={onOpenFilters} /></View>
  </View>
);
