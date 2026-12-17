'use client';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { sizes, spacing } from '@lelelolo/tokens';
import { friendlyOrderError } from '@lelelolo/types';
import { Button, Card, Field, H1, Muted, Notice, Stack } from '../../components/ui';
import { toE164 } from '../../lib/access';
import { getClient } from '../../lib/supabase';

/** Phone number and a code by SMS, the same sign-in as the apps. */
export default function Login() {
  const router = useRouter();
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sent, setSent] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const client = getClient();

  const send = async () => {
    const e164 = toE164(phone);
    if (!client) { setError('The website is not connected yet. See apps/web/.env.example'); return; }
    if (!e164) { setError('Enter your phone number, for example 081 234 5678'); return; }
    setBusy(true); setError(null);
    const { error: e } = await client.auth.signInWithOtp({ phone: e164 });
    setBusy(false);
    if (e) setError(friendlyOrderError(e.message)); else setSent(e164);
  };
  const verify = async () => {
    if (!client || !sent) return;
    setBusy(true); setError(null);
    const { error: e } = await client.auth.verifyOtp({ phone: sent, token: code.trim(), type: 'sms' });
    setBusy(false);
    if (e) setError('That code did not work. Check it and try again'); else router.replace('/');
  };

  return (
    <main style={{ padding: spacing.xl, maxWidth: sizes.pageForm, margin: '0 auto' }}>
      <Card>
        <H1>Sign in</H1>
        <Muted>Lelelolo admin · Beta</Muted>
        <Muted>By signing in you agree to the <a href="/terms">terms</a> and the <a href="/privacy">privacy policy</a>.</Muted>
        {sent === null ? (
          <Stack>
            <Field kind="phone" label="Phone number" value={phone} onChange={setPhone} type="tel" inputMode="tel" placeholder="081 234 5678" />
            <Button label={busy ? 'Sending…' : 'Send code'} onClick={() => { void send(); }} disabled={busy} />
          </Stack>
        ) : (
          <Stack>
            <Muted>We sent a code to {sent}.</Muted>
            <Field kind="integer" label="Code" value={code} onChange={setCode} inputMode="numeric" maxLength={8} />
            <Button label={busy ? 'Checking…' : 'Sign in'} onClick={() => { void verify(); }} disabled={busy || code.trim().length < 4} />
            <Button label="Use another number" variant="secondary" onClick={() => { setSent(null); setCode(''); }} />
          </Stack>
        )}
        {error ? <Notice kind="error">{error}</Notice> : null}
      </Card>
    </main>
  );
}
