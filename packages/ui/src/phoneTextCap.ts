import { Text, TextInput } from 'react-native';
import { phoneTextMultiplierCap } from '@lelelolo/tokens';

type CanHaveDefaults = { defaultProps?: Record<string, unknown> };

/**
 * Limits how far the phone's own text-size setting may enlarge text on top of the admin's size, so the two together stay at most
 * TOTAL_TEXT_CAP times the normal size (packages/tokens). Without it, 130 percent plus a large phone setting would break rows.
 * Call after the admin's text settings are in place. Everything up to the cap still follows the phone's setting.
 */
export const capPhoneTextScaling = (): void => {
  const cap = phoneTextMultiplierCap();
  for (const component of [Text, TextInput] as CanHaveDefaults[]) {
    component.defaultProps = { ...component.defaultProps, maxFontSizeMultiplier: cap };
  }
};
