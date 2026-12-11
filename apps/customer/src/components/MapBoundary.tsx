import { Component, type ReactNode } from 'react';
import { Text, View } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { Button } from '@lelelolo/ui';

type Props = { children: ReactNode; onUseGrid: () => void };
type State = { message: string | null };

/**
 * A map that cannot start (native map module missing or broken) must not take the whole app down.
 * The error is shown and logged, never hidden; the person can switch to the grid and keep ordering.
 */
export class MapBoundary extends Component<Props, State> {
  state: State = { message: null };

  static getDerivedStateFromError(error: unknown): State {
    return { message: error instanceof Error ? error.message : String(error) };
  }

  componentDidCatch(error: unknown) {
    console.error('Map failed to render', error);
  }

  render() {
    if (this.state.message === null) return this.props.children;
    return (
      <View style={{ flex: 1, padding: spacing.lg, gap: spacing.md, justifyContent: 'center' }}>
        <Text accessibilityLiveRegion="polite" style={{ color: colors.text, fontSize: fontSizes.body, fontWeight: '600' }}>{translate('v.mapFailed')}</Text>
        <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{this.state.message}</Text>
        <Button label={translate('v.gridInstead')} onPress={this.props.onUseGrid} />
      </View>
    );
  }
}
