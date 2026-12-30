"""Patch 313 - Sign-in: when the code could not be sent, say so (it said the code was wrong).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-31_313_send_code_message.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch

p = Patch('313_send_code_message')
p.replace_once('packages/supabase/src/auth.ts',
"  if (/expired|invalid|token/i.test(e.message)) return translate('auth.codeWrong');\n  if (/phone/i.test(e.message)) return translate('auth.checkPhone');\n",
'  // The SMS service refused or failed. This comes first: its own text can also say "invalid", which must not read as a wrong code.\n  if (/error sending .*(otp|sms|code)/i.test(e.message)) return translate(\'auth.sendFailed\');\n  if (/expired|invalid|token/i.test(e.message)) return translate(step === \'verify\' ? \'auth.codeWrong\' : \'auth.checkPhone\');\n  if (/phone/i.test(e.message)) return translate(\'auth.checkPhone\');\n')
p.replace_once('packages/supabase/src/auth.ts',
'const friendly = (e: { message: string; status?: number }): string => {',
"/** `step` is what the person was doing: a wrong code can only be reported once a code was typed. */\nconst friendly = (e: { message: string; status?: number }, step: 'send' | 'verify' | 'signOut'): string => {")
p.replace_once('packages/supabase/src/auth.ts',
'    const { error } = await auth.signInWithOtp(role ? { phone: phoneE164, options: { data: { role } } } : { phone: phoneE164 });\n    return error ? { ok: false, message: friendly(error) }',
"    const { error } = await auth.signInWithOtp(role ? { phone: phoneE164, options: { data: { role } } } : { phone: phoneE164 });\n    return error ? { ok: false, message: friendly(error, 'send') }")
p.replace_once('packages/supabase/src/auth.ts',
"token: code.trim(), type: 'sms' });\n    return error ? { ok: false, message: friendly(error) }",
"token: code.trim(), type: 'sms' });\n    return error ? { ok: false, message: friendly(error, 'verify') }")
p.replace_once('packages/supabase/src/auth.ts',
"'global' : 'local' });\n    return error ? { ok: false, message: friendly(error) }",
"'global' : 'local' });\n    return error ? { ok: false, message: friendly(error, 'signOut') }")
p.replace_once('packages/i18n/src/messages/en.ts',
"  'auth.checkPhone':",
"  'auth.sendFailed': 'The code could not be sent. Please try again in a few minutes',\n  'auth.checkPhone':")
p.replace_once('packages/i18n/src/messages/th.ts',
"  'auth.checkPhone':",
"  'auth.sendFailed': 'ส่งรหัสไม่ได้ กรุณาลองอีกครั้งในอีกไม่กี่นาที',\n  'auth.checkPhone':")
p.replace_once('packages/supabase/src/supabase.test.ts',
'    const odd = createPhoneAuth(fake({ signOut:',
"    // What Supabase answers when the SMS service is not set up: nobody typed a code yet, so it must not say the code is wrong.\n    const noSms = createPhoneAuth(fake({ signInWithOtp: async () => ({ error: { message: 'Error sending confirmation OTP to provider: Authentication Error - invalid username', status: 422 } }) }));\n    expect(await noSms.sendCode('+66812345678')).toEqual({ ok: false, message: 'The code could not be sent. Please try again in a few minutes' });\n    const badPhone = createPhoneAuth(fake({ signInWithOtp: async () => ({ error: { message: 'Invalid phone number format (E.164 required)', status: 400 } }) }));\n    expect(await badPhone.sendCode('+66812345678')).toEqual({ ok: false, message: 'Check your phone number and try again' });\n    const odd = createPhoneAuth(fake({ signOut:")
p.replace_once('readme.txt',
'  2026-12-30  An invitation that is no longer valid now says so',
'  2026-12-31  Fix: when the sign-in code could not be sent, the apps said the code was wrong; they now say it could not be sent (patch 313).\n  2026-12-30  An invitation that is no longer valid now says so')
p.apply()
