"""Patch 296 - the website's Edge Function calls (translate-text, translate-messages, translate-app-wording, billing-checkout, billing-refund,
billing-set-price) answered the browser's OPTIONS pre-flight with 405 "POST only" and sent no CORS headers, so a browser could never reach them
(found by pressing Translate all on a test promo: "Could not translate: Thai", the log showed OPTIONS 405 on translate-text).
New supabase/functions/_shared/cors.ts; each function answers the pre-flight and adds the CORS headers to every answer.
Redeploy the six functions afterwards (the dashboard or the Supabase CLI).
Run: cd ~/Desktop/lelelolo && LELELOLO_ROOT=$PWD python3 .patch-backups/2026-12-29_296_cors_edge_functions.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch('296_cors_edge_functions')
OLD_JSON = "const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json' } });"
NEW_JSON = "import { CORS, preflight } from '../_shared/cors.ts';\nconst json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json', ...CORS } });"
OLD_POST = "  if (req.method !== 'POST') return json(405, { error: 'POST only' });"
NEW_POST = "  if (req.method === 'OPTIONS') return preflight();\n" + OLD_POST
for fn in ['translate-text', 'translate-messages', 'translate-app-wording', 'billing-checkout', 'billing-refund', 'billing-set-price']:
    f = f'supabase/functions/{fn}/index.ts'
    p.replace_once(f, OLD_JSON, NEW_JSON)
    p.replace_once(f, OLD_POST, NEW_POST)
p.create('packages/db-tests/src/cors.test.ts', """import { describe, expect, it } from 'vitest';
import { CORS, preflight } from '../../../supabase/functions/_shared/cors.ts';

describe('CORS for the Edge Functions the website calls', () => {
  it('answers the browser pre-flight with 204 and lets the sign-in and content headers through', () => {
    const r = preflight();
    expect(r.status).toBe(204);
    expect(r.headers.get('access-control-allow-origin')).toBe('*');
    expect(r.headers.get('access-control-allow-methods')).toContain('POST');
    for (const h of ['authorization', 'apikey', 'content-type', 'x-client-info']) expect(r.headers.get('access-control-allow-headers')).toContain(h);
  });
  it('is a plain list of headers that every function adds to its answers', () => {
    expect(Object.keys(CORS).sort()).toEqual(['access-control-allow-headers', 'access-control-allow-methods', 'access-control-allow-origin']);
  });
});
""")
p.apply()
