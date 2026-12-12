"use client";

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { INVITE_TOKEN, InviteViewSchema, partnerAppInviteUrl, toInviteView, type InviteView } from '@lelelolo/types';
import { getClient } from '../../../lib/supabase';
import { H1, Muted, Notice, Stack, Button, Row } from '../../../components/ui';

/** What a person sees after tapping an invitation link or scanning a poster. No sign-in. Plain words, and a way to stop the messages. */
export default function InvitePage() {
  const { token } = useParams<{ token: string }>();
  const [view, setView] = useState<InviteView | null | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const [stopped, setStopped] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const client = getClient();
    if (!INVITE_TOKEN.test(token)) { setView(null); return; }
    if (!client) { setError('This website is not connected to the database yet.'); return; }
    void client.rpc('open_invite', { p_token: token }).then(({ data, error: e }) => {
      if (e) { setError('The invitation could not be loaded. Please try again later.'); return; }
      const parsed = InviteViewSchema.safeParse(data);
      if (!parsed.success) { setError('The invitation could not be loaded. Please try again later.'); return; }
      const v = toInviteView(parsed.data);
      setView(v.valid ? v : null);
      setStopped(v.optedOut);
    });
  }, [token]);

  const stop = async () => {
    const client = getClient();
    if (!client) return;
    setBusy(true);
    const { error: e } = await client.rpc('opt_out_invite', { p_token: token });
    setBusy(false);
    if (e) setError('That did not work. Please try again.'); else setStopped(true);
  };

  if (error) return <Notice kind="error">{error}</Notice>;
  if (view === undefined) return <Muted>Loading…</Muted>;
  if (view === null) return <Notice kind="error">This invitation link is not valid. Ask the person who sent it for a new one.</Notice>;
  const sender = view.brand ?? 'lelelolo';
  return (
    <Stack>
      <H1>{view.language === 'th' ? `${sender} เชิญคุณเปิดร้านบนแอป` : `${sender} invites you to put your services online`}</H1>
      <Muted>
        {view.language === 'th'
          ? 'ลูกค้าใกล้คุณจะเห็นร้านบนแผนที่ คุยแชท จอง และชำระเงินได้ในแอป เปิดแอปพาร์ทเนอร์เพื่อเริ่มต้น'
          : 'Customers near you find your shop on a map, chat, book and pay in the app. Open the partner app to get started.'}
      </Muted>
      <Row>
        <a href={partnerAppInviteUrl(token)}><Button label={view.language === 'th' ? 'เปิดแอปพาร์ทเนอร์' : 'Open the partner app'} /></a>
      </Row>
      <Muted>{view.language === 'th' ? 'ยังไม่มีแอป? ติดตั้งแอปพาร์ทเนอร์ของ lelelolo จากร้านแอปของคุณ แล้วเปิดลิงก์นี้อีกครั้ง' : 'No app yet? Install the lelelolo partner app from your app store, then open this link again.'}</Muted>
      {stopped
        ? <Notice kind="ok">{view.language === 'th' ? 'เราจะไม่ส่งข้อความถึงคุณอีก' : 'We will not message you again.'}</Notice>
        : <Row><Button label={view.language === 'th' ? 'ไม่รับข้อความอีก' : 'Stop these messages'} variant="secondary" onClick={() => { void stop(); }} disabled={busy} /></Row>}
    </Stack>
  );
}
