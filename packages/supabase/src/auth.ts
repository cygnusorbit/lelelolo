/** Chosen when someone first signs up. The database accepts only these two (0004_signup_profiles.sql). */
export type SignUpRole = 'customer' | 'vendor';

export type AuthResult = { ok: true } | { ok: false; message: string };

/** The small slice of supabase.auth that we use, so it can be tested without a network. */
export type AuthClient = {
  signInWithOtp: (args: { phone: string; options?: { data: { role: SignUpRole } } }) => Promise<{ error: { message: string; status?: number } | null }>;
  verifyOtp: (args: { phone: string; token: string; type: 'sms' }) => Promise<{ error: { message: string; status?: number } | null }>;
  signOut: () => Promise<{ error: { message: string } | null }>;
};

const friendly = (e: { message: string; status?: number }): string => {
  if (e.status === 429 || /rate|too many/i.test(e.message)) return 'Too many tries. Please wait a minute and try again';
  if (/expired|invalid|token/i.test(e.message)) return 'That code is not right or has expired. Request a new one';
  if (/phone/i.test(e.message)) return 'Check your phone number and try again';
  return 'Something went wrong. Please try again';
};

export const createPhoneAuth = (auth: AuthClient) => ({
  sendCode: async (phoneE164: string, role?: SignUpRole): Promise<AuthResult> => {
    const { error } = await auth.signInWithOtp(role ? { phone: phoneE164, options: { data: { role } } } : { phone: phoneE164 });
    return error ? { ok: false, message: friendly(error) } : { ok: true };
  },
  verifyCode: async (phoneE164: string, code: string): Promise<AuthResult> => {
    const { error } = await auth.verifyOtp({ phone: phoneE164, token: code.trim(), type: 'sms' });
    return error ? { ok: false, message: friendly(error) } : { ok: true };
  },
  signOut: async (): Promise<AuthResult> => {
    const { error } = await auth.signOut();
    return error ? { ok: false, message: friendly(error) } : { ok: true };
  },
});
export type PhoneAuth = ReturnType<typeof createPhoneAuth>;
