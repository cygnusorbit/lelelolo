import { describe, expect, it, vi } from 'vitest';
import { createPhoneAuth, type AuthClient } from './auth';
import { readSupabaseConfig } from './config';

const fake = (over: Partial<AuthClient> = {}): AuthClient => ({
  signInWithOtp: vi.fn(async () => ({ error: null })),
  verifyOtp: vi.fn(async () => ({ error: null })),
  signOut: vi.fn(async () => ({ error: null })),
  ...over,
});

describe('readSupabaseConfig', () => {
  it('returns null until both values are set', () => {
    expect(readSupabaseConfig({})).toBeNull();
    expect(readSupabaseConfig({ EXPO_PUBLIC_SUPABASE_URL: 'https://x.supabase.co' })).toBeNull();
    expect(readSupabaseConfig({ EXPO_PUBLIC_SUPABASE_URL: '  ', EXPO_PUBLIC_SUPABASE_ANON_KEY: 'k' })).toBeNull();
  });
  it('accepts https and local development URLs only', () => {
    expect(readSupabaseConfig({ EXPO_PUBLIC_SUPABASE_URL: 'https://x.supabase.co', EXPO_PUBLIC_SUPABASE_ANON_KEY: 'k' })).toEqual({ url: 'https://x.supabase.co', anonKey: 'k' });
    expect(readSupabaseConfig({ EXPO_PUBLIC_SUPABASE_URL: 'http://127.0.0.1:54321', EXPO_PUBLIC_SUPABASE_ANON_KEY: 'k' })).not.toBeNull();
    expect(readSupabaseConfig({ EXPO_PUBLIC_SUPABASE_URL: 'http://evil.example.com', EXPO_PUBLIC_SUPABASE_ANON_KEY: 'k' })).toBeNull();
    expect(readSupabaseConfig({ EXPO_PUBLIC_SUPABASE_URL: 'not a url', EXPO_PUBLIC_SUPABASE_ANON_KEY: 'k' })).toBeNull();
  });
});

describe('phone auth', () => {
  it('sends the code and verifies it with the sms type, trimming the token', async () => {
    const c = fake();
    const a = createPhoneAuth(c);
    expect(await a.sendCode('+66812345678')).toEqual({ ok: true });
    expect(c.signInWithOtp).toHaveBeenCalledWith({ phone: '+66812345678' });
    expect(await a.verifyCode('+66812345678', ' 123456 ')).toEqual({ ok: true });
    expect(c.verifyOtp).toHaveBeenCalledWith({ phone: '+66812345678', token: '123456', type: 'sms' });
  });
  it('turns provider errors into plain messages and never leaks raw ones', async () => {
    const limited = createPhoneAuth(fake({ signInWithOtp: async () => ({ error: { message: 'SMS rate limit exceeded', status: 429 } }) }));
    expect(await limited.sendCode('+66812345678')).toEqual({ ok: false, message: 'Too many tries. Please wait a minute and try again' });
    const bad = createPhoneAuth(fake({ verifyOtp: async () => ({ error: { message: 'Token has expired or is invalid' } }) }));
    expect(await bad.verifyCode('+66812345678', '000000')).toEqual({ ok: false, message: 'That code is not right or has expired. Request a new one' });
    // What Supabase answers when the SMS service is not set up: nobody typed a code yet, so it must not say the code is wrong.
    const noSms = createPhoneAuth(fake({ signInWithOtp: async () => ({ error: { message: 'Error sending confirmation OTP to provider: Authentication Error - invalid username', status: 422 } }) }));
    expect(await noSms.sendCode('+66812345678')).toEqual({ ok: false, message: 'The code could not be sent. Please try again in a few minutes' });
    const badPhone = createPhoneAuth(fake({ signInWithOtp: async () => ({ error: { message: 'Invalid phone number format (E.164 required)', status: 400 } }) }));
    expect(await badPhone.sendCode('+66812345678')).toEqual({ ok: false, message: 'Check your phone number and try again' });
    const odd = createPhoneAuth(fake({ signOut: async () => ({ error: { message: 'pg connection reset by peer 10.0.0.5' } }) }));
    const r = await odd.signOut();
    expect(r).toEqual({ ok: false, message: 'Something went wrong. Please try again' });
  });
});
