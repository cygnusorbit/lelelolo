'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { TEAM_INVITE_TOKEN, TeamInvitePreviewRowSchema, partnerAppTeamUrl, toTeamInvitePreview } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
import { H1, Muted, Notice, Stack, Button, Row } from '../../../components/ui';

/** What a person sees after scanning a Team invitation QR code with the phone camera. No sign-in. Opens the partner app, where they tap Join Team. */
export default function TeamInvitePage() {
  const { token } = useParams<{ token: string }>();
  const [shop, setShop] = useState<string | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const client = getClient();
    if (!TEAM_INVITE_TOKEN.test(token)) { setShop(null); return; }
    if (!client) { setError('This website is not connected to the database yet.'); return; }
    void client.rpc('team_invite_preview', { p_token: token }).then(({ data, error: e }) => {
      const parsed = e ? null : TeamInvitePreviewRowSchema.safeParse(data);
      if (!parsed || !parsed.success) { setError('The invitation could not be loaded. Please try again later.'); return; }
      setShop(toTeamInvitePreview(parsed.data));
    });
  }, [token]);

  if (error) return <Notice kind="error">{error}</Notice>;
  if (shop === undefined) return <Muted>Loading…</Muted>;
  if (shop === null) return <Notice kind="error">This invitation is not valid any more. Ask the person who sent it for a new one.</Notice>;
  return (
    <Stack>
      <H1>{shop.trim() === '' ? 'You are invited to join a Team' : `${shop} invites you to join its Team`}</H1>
      <Muted>Open the partner app, sign in with your phone number, then tap Join Team on the home screen. You will work as a driver for this shop.</Muted>
      <Row>
        <a href={partnerAppTeamUrl(token)}><Button label="Open the partner app" /></a>
      </Row>
      <Muted>No app yet? Install the lelelolo partner app from your app store, then open this page again.</Muted>
    </Stack>
  );
}
