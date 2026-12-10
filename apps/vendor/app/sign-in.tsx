import { Redirect } from 'expo-router';
import { useState } from 'react';
import { Text } from 'react-native';
import { colors, fontSizes } from '@lelelolo/tokens';
import { Button, Screen, TextField } from '@lelelolo/ui';
import { isValidOtp, toE164 } from '@lelelolo/vendor-core';
import { useAuth } from '../src/state/AuthProvider';

export default function SignIn() {
  const { status, phoneAuth } = useAuth();
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (status === 'signed_in' || status === 'unconfigured') return <Redirect href="/" />;

  const send = async () => {
    const e164 = toE164(phone);
    if (!e164) { setError('Enter a valid phone number'); return; }
    if (!phoneAuth) return;
    setBusy(true); setError(null);
    const r = await phoneAuth.sendCode(e164);
    setBusy(false);
    if (r.ok) setSentTo(e164); else setError(r.message);
  };
  const verify = async () => {
    if (!sentTo || !phoneAuth) return;
    if (!isValidOtp(code)) { setError('Enter the 6-digit code'); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.verifyCode(sentTo, code);
    setBusy(false);
    if (!r.ok) setError(r.message); // on success the auth listener moves us on
  };

  return (
    <Screen title="Sign in">
      {sentTo === null ? (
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
      )}
    </Screen>
  );
}
