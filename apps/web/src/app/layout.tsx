import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';
import { colors } from '@lelelolo/tokens';
import { BetaBanner } from '../components/BetaBanner';

export const metadata: Metadata = { title: 'Lelelolo admin', description: 'Master admin and franchise dashboard' };
export const viewport: Viewport = { width: 'device-width', initialScale: 1 };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, background: colors.background, color: colors.text, fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Thai", sans-serif' }}><BetaBanner />{children}</body>
    </html>
  );
}
