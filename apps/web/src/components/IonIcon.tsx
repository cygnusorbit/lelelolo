'use client';
import type { CSSProperties } from 'react';
import { IONICON_CODES } from '../lib/ionicons.generated';

/** True when the name is a real Expo (Ionicons) icon. */
export const isIonIcon = (name: string): boolean => Object.prototype.hasOwnProperty.call(IONICON_CODES, name);

/** Loads the Ionicons font (the same file the apps draw with). Render once on a page that shows icons. */
export const IonFontFace = () => (
  <style>{"@font-face{font-family:'IoniconsWeb';src:url('/fonts/Ionicons.ttf') format('truetype');font-display:block}"}</style>
);

/** One icon, drawn from the font. Decorative: the name next to it carries the meaning. */
export const IonIcon = ({ name, size = 22, color, style }: { name: string; size?: number; color?: string; style?: CSSProperties }) => {
  const code = IONICON_CODES[name];
  if (code === undefined) return null;
  return <span aria-hidden style={{ fontFamily: 'IoniconsWeb', fontSize: size, lineHeight: 1, color, fontStyle: 'normal', fontWeight: 'normal', display: 'inline-block', ...style }}>{String.fromCodePoint(code)}</span>;
};
