'use client';
import { useEffect, useState } from 'react';
import { BetaInfoSchema, toBetaInfo } from '@lelelolo/types';
import { colors, spacing, textStyles } from '@lelelolo/tokens';
import { getClient } from '../lib/supabase';
import { themeVar } from '../lib/webTheme';

/** A slim note at the top of every page while the beta is open. Shows nothing when the beta is closed or the server cannot be reached. */
export const BetaBanner = () => {
  const [text, setText] = useState<string | null>(null);
  useEffect(() => {
    const client = getClient();
    if (!client) return;
    let alive = true;
    void client.rpc('beta_info').then(({ data, error }) => {
      const parsed = BetaInfoSchema.safeParse(data);
      if (!alive || error || !parsed.success) return;
      const info = toBetaInfo(parsed.data);
      if (info.open) setText(`Beta: everything is free for now. Paid plans come later, and we will tell you before anything changes.${info.endsOn ? ` The beta runs until ${info.endsOn}.` : ''}`);
    });
    return () => { alive = false; };
  }, []);
  if (!text) return null;
  return <div role="status" style={{ background: colors.primarySoft, ...textStyles.caption, color: themeVar.text, padding: `${spacing.sm}px ${spacing.lg}px` }}>{text}</div>;
};
