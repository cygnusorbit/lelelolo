// Single source of design tokens. Apps must import from here; never hard-code colours, spacing or fonts.
export const colors = {
  primary: '#0F766E',
  primaryText: '#FFFFFF',
  background: '#FFFFFF',
  surface: '#F5F7F8',
  border: '#D9DEE2',
  text: '#16202A',
  textMuted: '#5B6773',
  success: '#15803D',
  warning: '#B45309',
  danger: '#B91C1C',
  sponsored: '#7C3AED',
  toggleOff: '#B8C0C7',
  toggleKnob: '#FFFFFF',
} as const;

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;
export const radius = { sm: 6, md: 12, lg: 20, pill: 999 } as const;
export const fontSizes = { caption: 12, body: 15, title: 18, headline: 24 } as const;
export const fontWeights = { regular: '400', medium: '500', bold: '700' } as const;
export const minHitArea = 44;
export const sizes = { avatar: 96, pin: 44, toggleTrackWidth: 48, toggleTrackHeight: 28, toggleKnob: 22, sliderThumb: 24, sliderTrack: 4, labelColumn: 64, photo: 200, borderThin: 1, borderThick: 2 } as const;

export const tokens = { colors, spacing, radius, fontSizes, fontWeights, minHitArea, sizes } as const;
export type Tokens = typeof tokens;
