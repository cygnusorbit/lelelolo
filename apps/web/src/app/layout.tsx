import type { CSSProperties } from 'react';
import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import { IBM_Plex_Sans } from 'next/font/google';
import { DEFAULT_WEB_THEME } from '@lelelolo/tokens';
import { BetaBanner } from '../components/BetaBanner';
import { CountryGate } from '../components/CountryGate';
import { allThemeVars, themeBootScript, themeVar } from '../lib/webTheme';

/** Sash theme font. Self-hosted by Next at build time (no request to Google from the browser); Thai falls back to Noto Sans Thai. */
const plex = IBM_Plex_Sans({ subsets: ['latin'], weight: ['400', '500', '600', '700'], display: 'swap', variable: '--lx-font-plex' });

export const metadata: Metadata = { title: 'Lelelolo admin', description: 'Master admin and franchise dashboard' };
export const viewport: Viewport = { width: 'device-width', initialScale: 1 };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    // The head script may switch <html> to the person's saved theme before React starts, so its style can differ from the server's.
    <html lang="en" className={plex.variable} data-web-theme={DEFAULT_WEB_THEME} style={allThemeVars()[DEFAULT_WEB_THEME] as CSSProperties} suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: themeBootScript() }} /></head>
      <body style={{ margin: 0, background: themeVar.page, color: themeVar.text, fontFamily: themeVar.font }}><BetaBanner /><CountryGate>{children}</CountryGate></body>
    </html>
  );
}
