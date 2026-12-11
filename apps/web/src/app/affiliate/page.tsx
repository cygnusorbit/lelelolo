"use client";

import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';
import QRCode from 'qrcode';
import { sizes, spacing } from '@lelelolo/tokens';
import { AffiliateSummarySchema, formatBaht, toAffiliateSummary, type AffiliateSummary } from '@lelelolo/types';
import { Button, Card, H1, H2, Muted, Notice, Row, Stack, Table } from '../../components/ui';
import { getClient } from '../../lib/supabase';
import { useSession } from '../../lib/useSession';

/** The affiliate's own page: code, share link, QR code to print, sign-ups, earnings and payouts. Payout details are entered in the app. */
export default function AffiliateDashboard() {
  const session = useSession();
  const router = useRouter();
  const [s, setS] = useState<AffiliateSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [qr, setQr] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  useEffect(() => { if (session.status === 'signed_out') router.replace('/login'); }, [session.status, router]);
  useEffect(() => {
    const client = getClient();
    if (session.status !== 'signed_in' || !client) return;
    void client.rpc('my_affiliate').then(({ data, error: e }) => {
      if (e) { setError('Your affiliate page could not be loaded.'); return; }
      const parsed = AffiliateSummarySchema.safeParse(data);
      if (parsed.success) setS(toAffiliateSummary(parsed.data)); else setError('Your affiliate page could not be loaded.');
    });
  }, [session.status]);
  const link = s && s.status === 'approved' ? s.link : null;
  useEffect(() => {
    if (!link) { setQr(null); return; }
    let alive = true;
    void QRCode.toString(link, { type: 'svg', margin: 1, errorCorrectionLevel: 'M' }).then((svg) => { if (alive) setQr(`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`); });
    return () => { alive = false; };
  }, [link]);
  const copy = async (text: string) => {
    try { await navigator.clipboard.writeText(text); setCopied(true); } catch { setCopied(false); } // some browsers block the clipboard; the link stays on screen to copy by hand
  };

  if (session.status === 'loading' || (session.status === 'signed_in' && s === null && !error)) return <main style={{ padding: spacing.xl }}><Muted>Loading…</Muted></main>;
  return (
    <main style={{ padding: spacing.xl, maxWidth: 760, margin: '0 auto' }}>
      <Stack gap={spacing.lg}>
        <Row><H1>Affiliate program</H1><Button label="Sign out" variant="secondary" onClick={() => { void session.signOut(); }} /></Row>
        {error ? <Notice kind="error">{error}</Notice> : null}
        {s?.status === 'none' ? <Card><Muted>You are not an affiliate yet. Apply in the lelelolo app under Account, then Affiliate program.</Muted></Card> : null}
        {s && s.status !== 'none' ? (
          <>
            <Card>
              <H2>Your code: {s.code}</H2>
              {s.status === 'waiting' ? <Muted>Waiting for approval. Your code starts working once the team approves it.</Muted> : null}
              {link ? (
                <>
                  <Row><span>{link}</span><Button label={copied ? 'Copied' : 'Copy link'} variant="secondary" onClick={() => { void copy(link); }} /></Row>
                  {qr ? <Row><img src={qr} alt={`QR code for ${link}`} width={sizes.photo} height={sizes.photo} /><a href={qr} download={`lelelolo-${s.code}.svg`}>Download QR code</a></Row> : null}
                </>
              ) : s.status === 'approved' ? <Muted>Share your code. A link and QR code appear here once the team sets the website address.</Muted> : null}
            </Card>
            {s.status === 'approved' ? (
              <>
                <Card>
                  <H2>Sign-ups and earnings</H2>
                  <Muted>{`Providers: ${s.providers} · Franchises: ${s.franchises}. Commission waits ${s.refundWindowDays} days (refund window), is then approved and paid monthly.`}</Muted>
                  <Table head={['Waiting', 'Approved', 'Paid']} empty="" rows={[[formatBaht(s.pendingMinor), formatBaht(s.approvedMinor), formatBaht(s.paidMinor)]]} />
                </Card>
                <Card>
                  <H2>Payouts</H2>
                  {!s.hasPayoutDetails ? <Notice kind="info">Add your PromptPay or bank details in the app (Affiliate program) so we can pay you.</Notice> : null}
                  <Table head={['Month', 'Commission', 'Tax withheld', 'You receive', 'Status']} empty="No payouts yet."
                    rows={s.payouts.map((p) => [p.period, formatBaht(p.grossMinor), formatBaht(p.withholdingMinor), formatBaht(p.netMinor), p.status === 'paid' ? 'Paid' : 'Due'])} />
                </Card>
              </>
            ) : null}
          </>
        ) : null}
      </Stack>
    </main>
  );
}
