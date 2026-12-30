// CORS for Edge Functions that the website calls from the browser (the apps do not need it).
// A browser first sends an OPTIONS "pre-flight" request; without an answer to it the real request is never sent.
// The functions check the person's sign-in themselves, so the origin can be open.
export const CORS: Record<string, string> = {
  'access-control-allow-origin': '*',
  'access-control-allow-headers': 'authorization, x-client-info, apikey, content-type',
  'access-control-allow-methods': 'POST, OPTIONS',
};

/** The answer to a browser's pre-flight request. */
export const preflight = (): Response => new Response(null, { status: 204, headers: CORS });
