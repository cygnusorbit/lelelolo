"use client";

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { colors, fontSizes, fontWeights, radius, spacing } from '@lelelolo/tokens';
import { getClient } from '../../../lib/supabase';
import { Card, H1, Muted, Notice, Stack } from '../../../components/ui';

/** Public page behind an affiliate's link: it shows the code to type in the lelelolo Partner app. Thai first (Bangkok launch), then English. */
export default function AffiliateLanding() {
  const { code } = useParams<{ code: string }>();
  const shown = (code ?? '').toUpperCase();
  const [ok, setOk] = useState<boolean | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const client = getClient();
    if (!client) { setError('This website is not connected to the database yet.'); return; }
    void client.rpc('affiliate_code_ok', { p_code: shown }).then(({ data, error: e }) => {
      if (e) setError('The code could not be checked. Please try again.'); else setOk(data === true);
    });
  }, [shown]);
  return (
    <main style={{ padding: spacing.xl, maxWidth: 560, margin: '0 auto' }}>
      <Stack gap={spacing.lg}>
        <H1>lelelolo</H1>
        {error ? <Notice kind="error">{error}</Notice> : null}
        {ok === null && !error ? <Muted>Loading…</Muted> : null}
        {ok === false ? <Notice kind="error">รหัสนี้ใช้ไม่ได้ · This code is not valid.</Notice> : null}
        {ok ? (
          <Card>
            <Muted>คุณได้รับคำเชิญให้เปิดร้านบน lelelolo · You were invited to open a shop on lelelolo.</Muted>
            <div aria-label={`Code ${shown}`} style={{ fontSize: fontSizes.headline, fontWeight: fontWeights.bold, letterSpacing: spacing.xs, color: colors.text, background: colors.background, borderRadius: radius.md, padding: spacing.md, textAlign: 'center' }}>{shown}</div>
            <Muted>ดาวน์โหลดแอป lelelolo Partner สมัครด้วยเบอร์โทรศัพท์ แล้วใส่รหัสนี้ในหน้า "โปรแกรมแนะนำ" ก่อนร้านของคุณได้รับการอนุมัติ</Muted>
            <Muted>Get the lelelolo Partner app, sign up with your phone number, and enter this code under "Affiliate program" before your shop is approved.</Muted>
          </Card>
        ) : null}
      </Stack>
    </main>
  );
}
