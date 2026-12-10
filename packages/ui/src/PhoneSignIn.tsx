import { useState } from 'react';
import { Text } from 'react-native';
import { colors, fontSizes } from '@lelelolo/tokens';
import { isValidOtp, toE164 } from '@lelelolo/types';
import { Button } from './Button';
import { TextField } from './TextField';

type Result = { ok: true } | { ok: false; message: string };
export type PhoneSignInProps = {
  /** null while Supabase is not configured: the form then explains instead of failing. */
  phoneAuth: { sendCode: (phoneE164: string, role?: 'customer' | 'vendor') => Promise<Result>; verifyCode: (phoneE164: string, code: string) => Promise<Result> } | null;
  role: 'customer' | 'vendor';
};

/** Two-step phone sign-in (number, then 6-digit code). On success the app's auth listener moves the person on. */
export const PhoneSignIn = ({ phoneAuth, role }: PhoneSignInProps) => {
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!phoneAuth) return <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Sign-in is not set up yet. See readme.txt to connect Supabase.</Text>;

  const send = async () => {
    const e164 = toE164(phone);
    if (!e164) { setError('Enter a valid phone number'); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.sendCode(e164, role);
    setBusy(false);
    if (r.ok) setSentTo(e164); else setError(r.message);
  };
  const verify = async () => {
    if (!sentTo) return;
    if (!isValidOtp(code)) { setError('Enter the 6-digit code'); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.verifyCode(sentTo, code);
    setBusy(false);
    if (!r.ok) setError(r.message);
  };

  return sentTo === null ? (
    <>
      <TextField label="Phone number" value={phone} onChangeText={setPhone} keyboardType="phone-pad" placeholder="081 234 5678" error={error} />
      <Button label={busy ? 'Sending…' : 'Send code'} onPress={send} disabled={busy} />
    </>
  ) : (
    <>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>We sent a code to {sentTo}</Text>
      <TextField label="6-digit code" value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={6} error={error} />
      <Button label={busy ? 'Checking…' : 'Verify and continue'} onPress={verify} disabled={busy} />
      <Button label="Use a different number" variant="secondary" onPress={() => { setSentTo(null); setCode(''); setError(null); }} />
    </>
  );
};
