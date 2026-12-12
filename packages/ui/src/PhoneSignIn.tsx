import { useState } from 'react';
import { Linking, Text } from 'react-native';
import { translate } from '@lelelolo/i18n';
import { colors, fontSizes } from '@lelelolo/tokens';
import { isValidOtp, toE164 } from '@lelelolo/types';
import { Button } from './Button';
import { TextField } from './TextField';

type Result = { ok: true } | { ok: false; message: string };
export type PhoneSignInProps = {
  /** null while Supabase is not configured: the form then explains instead of failing. */
  phoneAuth: { sendCode: (phoneE164: string, role?: 'customer' | 'vendor') => Promise<Result>; verifyCode: (phoneE164: string, code: string) => Promise<Result> } | null;
  role: 'customer' | 'vendor';
  /** Addresses of the terms and privacy pages on the website. Left out when this build has no website address. */
  termsUrl?: string | null;
  privacyUrl?: string | null;
};

/** Two-step phone sign-in (number, then 6-digit code). On success the app's auth listener moves the person on. */
export const PhoneSignIn = ({ phoneAuth, role, termsUrl = null, privacyUrl = null }: PhoneSignInProps) => {
  const [phone, setPhone] = useState('');
  const [code, setCode] = useState('');
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!phoneAuth) return <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{translate('signin.notSetUp')}</Text>;

  const send = async () => {
    const e164 = toE164(phone);
    if (!e164) { setError(translate('signin.validPhone')); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.sendCode(e164, role);
    setBusy(false);
    if (r.ok) setSentTo(e164); else setError(r.message);
  };
  const verify = async () => {
    if (!sentTo) return;
    if (!isValidOtp(code)) { setError(translate('signin.sixDigit')); return; }
    setBusy(true); setError(null);
    const r = await phoneAuth.verifyCode(sentTo, code);
    setBusy(false);
    if (!r.ok) setError(r.message);
  };

  return sentTo === null ? (
    <>
      <TextField label={translate('signin.phoneNumber')} value={phone} onChangeText={setPhone} keyboardType="phone-pad" placeholder="081 234 5678" error={error} />
      <Button label={busy ? translate('common.sending') : translate('signin.sendCode')} onPress={send} disabled={busy} />
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.caption }}>{translate('signin.agree')}</Text>
      {termsUrl ? <Button label={translate('onb.terms.read')} variant="secondary" onPress={() => { void Linking.openURL(termsUrl); }} /> : null}
      {privacyUrl ? <Button label={translate('onb.terms.readPrivacy')} variant="secondary" onPress={() => { void Linking.openURL(privacyUrl); }} /> : null}
    </>
  ) : (
    <>
      <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>{translate('signin.codeSentTo', { phone: sentTo })}</Text>
      <TextField label={translate('signin.sixDigitLabel')} value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={6} error={error} />
      <Button label={busy ? translate('signin.checking') : translate('signin.verify')} onPress={verify} disabled={busy} />
      <Button label={translate('signin.useDifferent')} variant="secondary" onPress={() => { setSentTo(null); setCode(''); setError(null); }} />
    </>
  );
};
