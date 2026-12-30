import { describe, expect, it } from 'vitest';
import { CORS, preflight } from '../../../supabase/functions/_shared/cors';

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
