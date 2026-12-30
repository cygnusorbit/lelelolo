import { createElement } from 'react';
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
