import Ionicons from '@expo/vector-icons/Ionicons';
import type { ComponentProps } from 'react';
import { colors, sizes } from '@lelelolo/tokens';

export type IconName = ComponentProps<typeof Ionicons>['name'];

/** The one icon set used in both apps (Ionicons, bundled with Expo). Decorative unless a label is given. */
export const AppIcon = ({ name, size = sizes.icon, color = colors.text, label }: { name: IconName; size?: number; color?: string; label?: string }) => (
  <Ionicons name={name} size={size} color={color} accessibilityLabel={label} accessibilityElementsHidden={!label} importantForAccessibility={label ? 'yes' : 'no-hide-descendants'} />
);
