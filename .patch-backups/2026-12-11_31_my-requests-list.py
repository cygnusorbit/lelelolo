"""Customer 'My requests' list. Follows the My orders pattern: api call + hook in packages/supabase, list row in packages/ui (OrderViews.tsx),
screen in apps/customer, entry button on the My orders screen. Status words come from one helper in packages/types so they are tested.
Run: python3 .patch-backups/2026-12-11_31_my-requests-list.py   (LELELOLO_ROOT overrides the repo folder)"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _patchlib import Patch

p = Patch("my-requests-list")

# 1. Types: one place for the status words.
p.replace_once(
    "packages/types/src/request.ts",
    "export const isRequestOpen = (r: Pick<RequestView, 'status' | 'expiresAtMs'>, nowMs: number): boolean => r.status === 'open' && nowMs < r.expiresAtMs;\n",
    "export const isRequestOpen = (r: Pick<RequestView, 'status' | 'expiresAtMs'>, nowMs: number): boolean => r.status === 'open' && nowMs < r.expiresAtMs;\n"
    "/** Short status for a requests list. An open request past its time shows as Expired. */\n"
    "export const requestStatusText = (r: Pick<RequestView, 'status' | 'expiresAtMs'>, nowMs: number): string =>\n"
    "  r.status === 'matched' ? 'Provider chosen' : r.status === 'cancelled' ? 'Cancelled' : isRequestOpen(r, nowMs) ? 'Looking nearby' : 'Expired';\n",
)
p.create("packages/types/src/request.test.ts", """import { describe, expect, it } from 'vitest';
import { requestStatusText } from './request';

const NOW = 1_000_000;
describe('requestStatusText', () => {
  it('says Looking nearby while an open request has time left', () => expect(requestStatusText({ status: 'open', expiresAtMs: NOW + 1 }, NOW)).toBe('Looking nearby'));
  it('says Expired when an open request ran out of time', () => {
    expect(requestStatusText({ status: 'open', expiresAtMs: NOW }, NOW)).toBe('Expired');
    expect(requestStatusText({ status: 'open', expiresAtMs: NOW - 1 }, NOW)).toBe('Expired');
  });
  it('shows chosen and cancelled whatever the clock says', () => {
    expect(requestStatusText({ status: 'matched', expiresAtMs: NOW - 5 }, NOW)).toBe('Provider chosen');
    expect(requestStatusText({ status: 'cancelled', expiresAtMs: NOW + 5 }, NOW)).toBe('Cancelled');
  });
});
""")

# 2. API: my own requests, newest first.
p.replace_once(
    "packages/supabase/src/requests.ts",
    "  async offersFor(requestId: string)",
    "  /** The signed-in customer's own requests, newest first. */\n"
    "  async listMyRequests(customerId: string): Promise<ApiResult<RequestView[]>> {\n"
    "    const { data, error } = await client.from('service_requests').select('id, category_id, note, budget_minor, payment_method, status, order_id, created_at, expires_at').eq('customer_id', customerId).order('created_at', { ascending: false }).limit(50);\n"
    "    if (error) return failed(error);\n"
    "    const rows = z.array(RequestRowSchema).safeParse(data);\n"
    "    return rows.success ? ok(rows.data.map(toRequestView)) : unexpected();\n"
    "  },\n\n"
    "  async offersFor(requestId: string)",
)
p.replace_once(
    "packages/supabase/src/phase5.test.ts",
    "  it('lists nothing when there are no offers', async () => {\n    const { client } = fake({ data: [] });\n    expect(await createRequestsApi(client).offersFor(ID)).toEqual({ ok: true, data: [] });\n  });\n",
    "  it('lists nothing when there are no offers', async () => {\n    const { client } = fake({ data: [] });\n    expect(await createRequestsApi(client).offersFor(ID)).toEqual({ ok: true, data: [] });\n  });\n"
    "  it('lists only my requests, newest first, and turns rows into views', async () => {\n"
    "    const row = { id: ID, category_id: ID, note: 'Leaking tap', budget_minor: 50000, payment_method: 'cash', status: 'open', order_id: null, created_at: '2026-12-11T01:00:00Z', expires_at: '2026-12-11T01:10:00Z' };\n"
    "    const { client, spy } = fake({ data: [row] });\n"
    "    const r = await createRequestsApi(client).listMyRequests(ID);\n"
    "    expect(r.ok && r.data[0]).toMatchObject({ id: ID, note: 'Leaking tap', budgetMinor: 50000, status: 'open' });\n"
    "    expect(spy).toHaveBeenCalledWith('eq', 'customer_id', ID);\n"
    "    expect(spy).toHaveBeenCalledWith('order', 'created_at', { ascending: false });\n"
    "  });\n"
    "  it('treats an unexpected requests payload as an error, not as an empty list', async () => {\n"
    "    const { client } = fake({ data: [{ nonsense: true }] });\n"
    "    expect((await createRequestsApi(client).listMyRequests(ID)).ok).toBe(false);\n"
    "  });\n",
)

# 3. Hook (same shape as useOrders) and the customer app's export list.
p.replace_once(
    "packages/supabase/src/hooks.ts",
    "  /** For providers: requests near them that they can answer, refreshed by polling. */\n",
    "  /** The signed-in customer's own requests. Refresh with reload. */\n"
    "  const useMyRequests = () => {\n"
    "    const apis = useApis();\n"
    "    const userId = getUserId();\n"
    "    const [requests, setRequests] = useState<RequestView[] | null>(null);\n"
    "    const [error, setError] = useState<string | null>(null);\n"
    "    const reload = useCallback(async () => {\n"
    "      if (!apis || !userId) return;\n"
    "      const r = await apis.requests.listMyRequests(userId);\n"
    "      if (r.ok) { setRequests(r.data); setError(null); } else setError(r.message);\n"
    "    }, [apis, userId]);\n"
    "    useEffect(() => { void reload(); }, [reload]);\n"
    "    return { requests, error, reload, configured: apis !== null };\n"
    "  };\n\n"
    "  /** For providers: requests near them that they can answer, refreshed by polling. */\n",
)
p.replace_once(
    "packages/supabase/src/hooks.ts",
    "useRequest, useOpenRequests, useVendorLocation, useOrderPhotos };\n};",
    "useRequest, useMyRequests, useOpenRequests, useVendorLocation, useOrderPhotos };\n};",
)
p.replace_once(
    "apps/customer/src/state/session.ts",
    "useRequest, useOpenRequests,",
    "useRequest, useMyRequests, useOpenRequests,",
)

# 4. List row (next to OrderListItem; packages/ui/src/index.ts already exports this file).
p.replace_once(
    "packages/ui/src/OrderViews.tsx",
    "import { formatBaht, formatOrderTime, paymentLabel, statusLabel, type ExtraView, type OrderItemView, type OrderView } from '@lelelolo/types';",
    "import { formatBaht, formatOrderTime, paymentLabel, statusLabel, type ExtraView, type OrderItemView, type OrderView, type RequestView } from '@lelelolo/types';",
)
p.replace_once(
    "packages/ui/src/OrderViews.tsx",
    "export type OrderDetailViewProps = {",
    "/** One row in the customer's requests list. */\n"
    "export const RequestListItem = ({ request, title, statusText, onPress }: { request: RequestView; title: string; statusText: string; onPress: () => void }) => (\n"
    "  <Pressable accessibilityRole=\"button\" accessibilityLabel={`${title}, ${statusText}`} onPress={onPress}>\n"
    "    <Card>\n"
    "      <Heading>{title}</Heading>\n"
    "      <Text style={{ color: colors.text, fontSize: fontSizes.body }}>{statusText}{request.budgetMinor !== null ? ` · budget ${formatBaht(request.budgetMinor)}` : ''}</Text>\n"
    "      <Muted>{request.note.trim() === '' ? 'No details' : request.note} · {paymentLabel[request.paymentMethod]}</Muted>\n"
    "    </Card>\n"
    "  </Pressable>\n"
    ");\n\n"
    "export type OrderDetailViewProps = {",
)

# 5. Screen, header title and the entry button.
p.create("apps/customer/app/requests/index.tsx", """import { useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';
import { colors, fontSizes, spacing } from '@lelelolo/tokens';
import { requestStatusText } from '@lelelolo/types';
import { Button, RequestListItem, Screen } from '@lelelolo/ui';
import { useAuth, useCategories, useMyRequests } from '../../src/state/session';

const CLOCK_MS = 15_000;

/** Every request I sent with Request now, newest first. Tap one to see its offers or the order it became. */
export default function MyRequests() {
  const router = useRouter();
  const { status } = useAuth();
  const { categories } = useCategories();
  const { requests, error, reload, configured } = useMyRequests();
  const [nowMs, setNowMs] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNowMs(Date.now()), CLOCK_MS);
    return () => clearInterval(t);
  }, []);
  const nameOf = (categoryId: string): string => categories.find((c) => c.id === categoryId)?.name ?? 'Request';

  return (
    <Screen scroll>
      {!configured ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>Not connected to Supabase yet, so there are no requests to show. See readme.txt to connect.</Text> : null}
      {configured && status === 'signed_out' ? <Button label="Sign in to see your requests" onPress={() => router.push('/sign-in')} /> : null}
      {error ? <Text accessibilityLiveRegion="polite" style={{ color: colors.danger, fontSize: fontSizes.body }}>{error}</Text> : null}
      {requests && requests.length === 0 ? <Text style={{ color: colors.textMuted, fontSize: fontSizes.body }}>You have not sent a request yet.</Text> : null}
      <View style={{ gap: spacing.md }}>
        {requests ? requests.map((r) => (
          <RequestListItem key={r.id} request={r} title={nameOf(r.categoryId)} statusText={requestStatusText(r, nowMs)} onPress={() => router.push({ pathname: '/request/[id]', params: { id: r.id } })} />
        )) : null}
      </View>
      {configured ? <Button label="Refresh" variant="secondary" onPress={() => { void reload(); }} /> : null}
    </Screen>
  );
}
""")
p.replace_once(
    "apps/customer/app/_layout.tsx",
    "        <Stack.Screen name=\"request/[id]\" options={{ title: 'Request' }} />\n",
    "        <Stack.Screen name=\"request/[id]\" options={{ title: 'Request' }} />\n        <Stack.Screen name=\"requests/index\" options={{ title: 'My requests' }} />\n",
)
p.replace_once(
    "apps/customer/app/orders/index.tsx",
    "      {configured ? <Button label=\"Refresh\" variant=\"secondary\" onPress={() => { void reload(); }} /> : null}\n",
    "      {configured && status === 'signed_in' ? <Button label=\"My requests\" variant=\"secondary\" onPress={() => router.push('/requests')} /> : null}\n      {configured ? <Button label=\"Refresh\" variant=\"secondary\" onPress={() => { void reload(); }} /> : null}\n",
)

p.apply()
