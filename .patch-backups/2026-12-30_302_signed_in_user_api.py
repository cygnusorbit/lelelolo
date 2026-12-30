"""Patch 302 - the account, vouchers and beta APIs could never read the signed-in user (React "Invalid hook call"), so the Account profile card,
photo, preferred payment, vouchers and the Founding vendor badge did not load. Found by running the apps in a browser. Logs the test run too.
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-30_302_signed_in_user_api.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _patchlib import Patch
p = Patch('302_signed_in_user_api')
F = 'packages/supabase/src/hooks.ts'
p.replace_once(F, """  const useApis = (): Apis | null => {
    const client = getClient();
""", """  const useApis = (): Apis | null => {
    const client = getClient();
    // getUserId reads React context, so it may only run while rendering. The APIs ask for the user later (in an effect or a tap), so they read this copy.
    const userIdRef = useRef<string | null>(null);
    userIdRef.current = getUserId();
""")
for api in ('createVouchersApi', 'createAccountApi', 'createBetaApi'):
    p.replace_once(F, f"{api}(client, getUserId)", f"{api}(client, () => userIdRef.current)")
p.create('packages/supabase/src/session.test.ts', """import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import type { Apis } from './hooks';
import { createSessionKit } from './session';

describe('the APIs of a session', () => {
  it('can ask who is signed in after rendering (in an effect or a tap), not only while rendering', async () => {
    const kit = createSessionKit({ EXPO_PUBLIC_SUPABASE_URL: 'http://localhost:1', EXPO_PUBLIC_SUPABASE_ANON_KEY: 'test' });
    const seen: { apis: Apis | null } = { apis: null };
    const Screen = () => { seen.apis = kit.useApis(); return null; };
    renderToString(createElement(kit.AuthProvider, null, createElement(Screen)));
    // Nobody is signed in: a plain answer. Before the fix this threw "Invalid hook call".
    expect(await seen.apis?.beta.amFounding()).toEqual({ ok: true, data: false });
    expect((await seen.apis?.account.profile())?.ok).toBe(false);
  });
});
""")
p.replace_once('readme.txt', "  2026-12-30  Plan: restaurants and supermarkets,", """  2026-12-30  Fix: the Account profile card, profile photo, preferred payment, vouchers and the Founding vendor badge never loaded in either app (the signed-in user was read outside a React render; patch 302).
  2026-12-30  Plan: restaurants and supermarkets,""")
p.replace_once('docs/STATUS.md', "Not seen on a phone or in a browser. Still open: the shop's own details",
 "Tested 2026-12-30 with the real screens of both apps and the website in a browser, against a local copy of the database (all migrations, real permissions): checklist item 95 passes, in English, and the Products screen opens in Thai. Not run on a phone or the Simulator; photos and live updates were not part of that run. Still open: the shop's own details")
p.apply()
