// Road route for the Customer's order page while the Vendor is On my way. Body: { "orderId": "...", "lat": 13.7, "lng": 100.5 } (the Customer's own position) with the
// Customer's sign-in; the answer is { polyline, distanceM, seconds } (polyline is Google's encoded line). The permission, the Master's switch and the daily limit are decided by
// public.road_route_check() in the database, called as the signed-in Customer (no service_role key). Nothing about positions is stored.
// Secrets: GOOGLE_ROUTES_API_KEY (a key limited to the Routes API; set it as a Supabase secret, never in a chat or in the app). Without it the function answers 503 and the app keeps the straight line.
// SUPABASE_URL and SUPABASE_ANON_KEY are provided by Supabase.
import { createClient } from 'npm:@supabase/supabase-js@2';
import { ROUTES_FIELD_MASK, parseRouteBody, parseRoutesResponse, routesRequestBody } from '../_shared/route.ts';

const json = (status: number, payload: unknown) => new Response(JSON.stringify(payload), { status, headers: { 'content-type': 'application/json' } });

Deno.serve(async (req) => {
  if (req.method !== 'POST') return json(405, { error: 'POST only' });
  const key = Deno.env.get('GOOGLE_ROUTES_API_KEY');
  if (!key) return json(503, { error: 'road route is not set up' });
  const auth = req.headers.get('authorization') ?? '';
  if (!/^Bearer\s+\S+/i.test(auth)) return json(401, { error: 'sign in first' });
  const parsed = parseRouteBody(await req.json().catch(() => null));
  if (!parsed.ok) return json(400, { error: parsed.error });

  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_ANON_KEY')!, { global: { headers: { authorization: auth } } });
  const { data, error } = await db.rpc('road_route_check', { p_order: parsed.orderId });
  if (error) return json(error.message.includes('sign in') ? 401 : 500, { error: 'could not check the order' });
  const check = data as { allowed: boolean; reason?: string; vendor_lat?: number; vendor_lng?: number };
  if (!check.allowed) return json(check.reason === 'limit_reached' ? 429 : 403, { error: check.reason ?? 'not allowed' });

  const res = await fetch('https://routes.googleapis.com/directions/v2:computeRoutes', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'X-Goog-Api-Key': key, 'X-Goog-FieldMask': ROUTES_FIELD_MASK },
    body: JSON.stringify(routesRequestBody({ lat: check.vendor_lat!, lng: check.vendor_lng! }, { lat: parsed.lat, lng: parsed.lng })),
  });
  if (!res.ok) return json(502, { error: 'the routing service did not answer' });
  const route = parseRoutesResponse(await res.json().catch(() => null));
  return route ? json(200, route) : json(502, { error: 'the routing service sent an answer I could not read' });
});
