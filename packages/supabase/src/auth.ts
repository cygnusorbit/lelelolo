import { translate } from '@lelelolo/i18n';
/** Chosen when someone first signs up. The database accepts only these two (0004_signup_profiles.sql). */
export type SignUpRole = 'customer' | 'vendor';

export type AuthResult = { ok: true } | { ok: false; message: string };

/** The small slice of supabase.auth that we use, so it can be tested without a network. */
export type AuthClient = {
  signInWithOtp: (args: { phone: string; options?: { data: { role: SignUpRole } } }) => Promise<{ error: { message: string; status?: number } | null }>;
  verifyOtp: (args: { phone: string; token: string; type: 'sms' }) => Promise<{ error: { message: string; status?: number } | null }>;
  signOut: (options?: { scope?: 'global' | 'local' | 'others' }) => Promise<{ error: { message: string } | null }>;
};

/** 'this_phone' ends only this phone's session; 'everywhere' ends every session (phones and website). */
export type SignOutScope = 'this_phone' | 'everywhere';

/** `step` is what the person was doing: a wrong code can only be reported once a code was typed. */
const friendly = (e: { message: string; status?: number }, step: 'send' | 'verify' | 'signOut'): string => {
  if (e.status === 429 || /rate|too many/i.test(e.message)) return translate('auth.tooManyTries');
  // The SMS service refused or failed. This comes first: its own text can also say "invalid", which must not read as a wrong code.
  if (/error sending .*(otp|sms|code)/i.test(e.message)) return translate('auth.sendFailed');
  if (/expired|invalid|token/i.test(e.message)) return translate(step === 'verify' ? 'auth.codeWrong' : 'auth.checkPhone');
  if (/phone/i.test(e.message)) return translate('auth.checkPhone');
  return translate('err.generic');
};

export const createPhoneAuth = (auth: AuthClient) => ({
  sendCode: async (phoneE164: string, role?: SignUpRole): Promise<AuthResult> => {
    const { error } = await auth.signInWithOtp(role ? { phone: phoneE164, options: { data: { role } } } : { phone: phoneE164 });
    return error ? { ok: false, message: friendly(error, 'send') } : { ok: true };
  },
  verifyCode: async (phoneE164: string, code: string): Promise<AuthResult> => {
    const { error } = await auth.verifyOtp({ phone: phoneE164, token: code.trim(), type: 'sms' });
    return error ? { ok: false, message: friendly(error, 'verify') } : { ok: true };
  },
  // Supabase signs out everywhere unless told otherwise, so "Sign out" names this phone's session explicitly.
  signOut: async (scope: SignOutScope = 'this_phone'): Promise<AuthResult> => {
    const { error } = await auth.signOut({ scope: scope === 'everywhere' ? 'global' : 'local' });
    return error ? { ok: false, message: friendly(error, 'signOut') } : { ok: true };
  },
});
export type PhoneAuth = ReturnType<typeof createPhoneAuth>;
