import Ionicons from '@expo/vector-icons/Ionicons';
import type { ComponentProps } from 'react';
import { colors, sizes } from '@lelelolo/tokens';

export type IconName = ComponentProps<typeof Ionicons>['name'];
/** True when a name from the database (badge icons) exists in the icon set, so an unknown name is never drawn as a blank. */
export const isIconName = (name: string): name is IconName => Object.prototype.hasOwnProperty.call(Ionicons.glyphMap, name);

/** The one icon set used in both apps (Ionicons, bundled with Expo). Decorative unless a label is given. */
export const AppIcon = ({ name, size = sizes.icon, color = colors.text, label }: { name: IconName; size?: number; color?: string; label?: string }) => (
  <Ionicons name={name} size={size} color={color} accessibilityLabel={label} accessibilityElementsHidden={!label} importantForAccessibility={label ? 'yes' : 'no-hide-descendants'} />
);
