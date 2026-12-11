import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createRequestsApi } from './requests';

const ROW = { radius_1_m: 2000, radius_2_m: 6000, radius_3_m: 12_000, widen_1_seconds: 90, widen_2_seconds: 200, leave_lead_minutes: 45, late_grace_minutes: 15 };
const client = (res: { data?: unknown; error?: { message: string } | null }) => {
  const from = vi.fn(() => ({ select: vi.fn(() => ({ maybeSingle: () => Promise.resolve({ data: res.data ?? null, error: res.error ?? null }) })) }));
  return { client: { from } as unknown as SupabaseClient, from };
};

describe('search settings', () => {
  it('reads the Master\'s settings', async () => {
    const { client: c, from } = client({ data: ROW });
    expect(await createRequestsApi(c).searchSettings()).toEqual({ ok: true, data: { radius1M: 2000, radius2M: 6000, radius3M: 12_000, widen1Seconds: 90, widen2Seconds: 200, leaveLeadMinutes: 45, lateGraceMinutes: 15 } });
    expect(from).toHaveBeenCalledWith('dispatch_settings');
  });
  it('falls back to the database defaults when the row is missing or wrong, so the screen still shows a distance', async () => {
    expect(await createRequestsApi(client({ data: null }).client).searchSettings()).toMatchObject({ ok: true, data: { radius1M: 3000, radius3M: 10_000 } });
    expect(await createRequestsApi(client({ data: { ...ROW, radius_1_m: 'far' } }).client).searchSettings()).toMatchObject({ ok: false });
  });
  it('shows a plain message when the request fails', async () => {
    const r = await createRequestsApi(client({ error: { message: 'JWT expired' } }).client).searchSettings();
    expect(r.ok).toBe(false);
  });
});
