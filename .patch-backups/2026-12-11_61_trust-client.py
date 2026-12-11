"""Phase 10 (client): order trust in types, Supabase api, hooks, shared views and both apps.
Follows: platform.ts / reviews.ts patterns (api factory + ApiResult), OrderViews.tsx (shared views take plain props), ToggleSwitch not used here (no on/off choices).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_61_trust-client.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_61_trust-client")
OV = "packages/types/src/orderView.ts"

p.replace_once(OV, "  proof_photo_count: z.number().int(),\n  created_at: z.string(),\n  franchises:", """  proof_photo_count: z.number().int(),
  created_at: z.string(),
  // Phase 10 (migration 0014). Optional so rows from an older database still read.
  cancel_reason: z.string().nullable().optional(),
  reschedule_count: z.number().int().optional(),
  completion_confirmed_at: z.string().nullable().optional(),
  completion_method: z.string().nullable().optional(),
  vendor_paid_at: z.string().nullable().optional(),
  customer_paid_confirmed_at: z.string().nullable().optional(),
  franchises:""")
p.replace_once(OV, "bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number; timeZone: string;\n};",
 """bookedStartMs: number | null; bookedEndMs: number | null; proofPhotoCount: number; createdAtMs: number; timeZone: string;
  cancelReason: string | null; rescheduleCount: number; completionConfirmed: boolean; completionMethod: 'code' | 'customer' | null;
  vendorMarkedPaid: boolean; paymentConfirmed: boolean;
};""")
p.replace_once(OV, "proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at), timeZone: row.franchises?.timezone ?? DEFAULT_TIME_ZONE,\n});",
 """proofPhotoCount: row.proof_photo_count, createdAtMs: ms(row.created_at), timeZone: row.franchises?.timezone ?? DEFAULT_TIME_ZONE,
  cancelReason: row.cancel_reason ?? null, rescheduleCount: row.reschedule_count ?? 0,
  completionConfirmed: (row.completion_confirmed_at ?? null) !== null,
  completionMethod: row.completion_method === 'code' || row.completion_method === 'customer' ? row.completion_method : null,
  vendorMarkedPaid: (row.vendor_paid_at ?? null) !== null, paymentConfirmed: (row.customer_paid_confirmed_at ?? null) !== null,
});""")
p.replace_once("packages/types/src/booking.test.ts", "proofPhotoCount: 0, createdAtMs: 0, timeZone: 'Asia/Bangkok', ...over })", "proofPhotoCount: 0, createdAtMs: 0, timeZone: 'Asia/Bangkok', cancelReason: null, rescheduleCount: 0, completionConfirmed: false, completionMethod: null, vendorMarkedPaid: false, paymentConfirmed: false, ...over })")

TRUST_TYPES = r'''import { z } from 'zod';
import type { OrderView } from './orderView';

export const MAX_RESCHEDULES = 2;

/** Free rescheduling: a booked, not-yet-started order, outside the franchise's window, at most twice. The database decides again. */
export const canReschedule = (order: OrderView, nowMs: number, windowMinutes: number): boolean =>
  order.bookedStartMs !== null && (order.status === 'requested' || order.status === 'accepted')
  && order.rescheduleCount < MAX_RESCHEDULES && order.bookedStartMs - nowMs >= windowMinutes * 60_000;

/** The customer may report that the provider did not come, once the grace time after the booked start has passed. */
export const canReportNoShow = (order: OrderView, nowMs: number, graceMinutes: number): boolean =>
  order.bookedStartMs !== null && (order.status === 'accepted' || order.status === 'on_the_way') && nowMs >= order.bookedStartMs + graceMinutes * 60_000;

/** Whether the job is at a point where it can be confirmed or paid for. */
export const jobStarted = (order: OrderView): boolean => order.status === 'started' || order.status === 'done';

export type PaymentStep = 'none' | 'vendorMarks' | 'customerConfirms' | 'settled';
export const paymentStep = (order: OrderView): PaymentStep => {
  if (!jobStarted(order)) return 'none';
  if (!order.vendorMarkedPaid) return 'vendorMarks';
  return order.paymentConfirmed ? 'settled' : 'customerConfirms';
};

export const ReliabilityRowSchema = z.object({ vendor_id: z.string().uuid(), done_count: z.number().int(), strike_count: z.number().int(), score: z.number().int().nullable() });
export type Reliability = { vendorId: string; doneCount: number; strikeCount: number; score: number | null };
export const toReliability = (row: z.infer<typeof ReliabilityRowSchema>): Reliability => ({ vendorId: row.vendor_id, doneCount: row.done_count, strikeCount: row.strike_count, score: row.score });

export const CodeRowSchema = z.object({ code: z.string().regex(/^[0-9]{4}$/) });
export const isCompletionCode = (text: string): boolean => /^[0-9]{4}$/.test(text.trim());

/** The franchise's rules as the apps need them. */
export const OrderRulesRowSchema = z.object({ reschedule_window_minutes: z.number().int(), no_show_grace_minutes: z.number().int(), late_cancel_minutes: z.number().int() });
export type OrderRules = { rescheduleWindowMinutes: number; noShowGraceMinutes: number; lateCancelMinutes: number };
export const defaultOrderRules: OrderRules = { rescheduleWindowMinutes: 120, noShowGraceMinutes: 30, lateCancelMinutes: 120 };
export const toOrderRules = (row: z.infer<typeof OrderRulesRowSchema>): OrderRules => ({ rescheduleWindowMinutes: row.reschedule_window_minutes, noShowGraceMinutes: row.no_show_grace_minutes, lateCancelMinutes: row.late_cancel_minutes });
'''
p.create("packages/types/src/trust.ts", TRUST_TYPES)
p.create("packages/types/src/trust.test.ts", r'''import { describe, expect, it } from 'vitest';
import { canReportNoShow, canReschedule, isCompletionCode, paymentStep, toOrderView, OrderRowSchema } from './index';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const MIN = 60_000;
const order = (over: Record<string, unknown> = {}) => toOrderView(OrderRowSchema.parse({
  id: ID, vendor_id: ID, customer_id: ID, status: 'accepted', locked_price_minor: 100, approved_extras_minor: 0, payment_method: 'cash',
  booked_start: new Date(10_000 * MIN).toISOString(), booked_end: new Date(10_060 * MIN).toISOString(), proof_photo_count: 0, created_at: '2026-12-11T00:00:00Z', ...over,
}));

describe('trust helpers', () => {
  it('reads orders from before the trust columns existed', () => {
    expect(order()).toMatchObject({ rescheduleCount: 0, completionConfirmed: false, vendorMarkedPaid: false, paymentConfirmed: false, cancelReason: null, completionMethod: null });
  });
  it('rescheduling needs a booking, an early enough time, and fewer than two changes', () => {
    const o = order();
    expect(canReschedule(o, 10_000 * MIN - 121 * MIN, 120)).toBe(true);
    expect(canReschedule(o, 10_000 * MIN - 119 * MIN, 120)).toBe(false);
    expect(canReschedule(order({ reschedule_count: 2 }), 0, 120)).toBe(false);
    expect(canReschedule(order({ booked_start: null, booked_end: null }), 0, 120)).toBe(false);
    expect(canReschedule(order({ status: 'on_the_way' }), 0, 120)).toBe(false);
  });
  it('a no-show can be reported only after the grace time', () => {
    expect(canReportNoShow(order(), 10_000 * MIN + 29 * MIN, 30)).toBe(false);
    expect(canReportNoShow(order(), 10_000 * MIN + 30 * MIN, 30)).toBe(true);
    expect(canReportNoShow(order({ status: 'started' }), 10_000 * MIN + 90 * MIN, 30)).toBe(false);
  });
  it('payment goes provider first, then customer', () => {
    expect(paymentStep(order())).toBe('none');
    expect(paymentStep(order({ status: 'started' }))).toBe('vendorMarks');
    expect(paymentStep(order({ status: 'started', vendor_paid_at: '2026-12-11T01:00:00Z' }))).toBe('customerConfirms');
    expect(paymentStep(order({ status: 'done', vendor_paid_at: '2026-12-11T01:00:00Z', customer_paid_confirmed_at: '2026-12-11T01:05:00Z' }))).toBe('settled');
  });
  it('checks the 4-digit code shape', () => {
    expect(isCompletionCode('0427')).toBe(true);
    expect(isCompletionCode(' 0427 ')).toBe(true);
    expect(isCompletionCode('427')).toBe(false);
    expect(isCompletionCode('12a4')).toBe(false);
  });
});
''')
p.replace_once("packages/types/src/index.ts", "export * from './platform';\n", "export * from './platform';\nexport * from './trust';\n")

TRUST_API = r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import { CodeRowSchema, OrderRulesRowSchema, ReliabilityRowSchema, defaultOrderRules, isCompletionCode, toOrderRules, toReliability, type OrderRules, type Reliability } from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Rescheduling, the shows-up guarantee, completion confirmation and payment confirmation. All changes go through database functions. */
export const createTrustApi = (client: SupabaseClient) => {
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    reschedule: (orderId: string, startMs: number): Promise<ApiResult<null>> => call('reschedule_order', { p_order: orderId, p_start: new Date(startMs).toISOString() }),
    reportNoShow: (orderId: string): Promise<ApiResult<null>> => call('report_no_show', { p_order: orderId }),
    /** The customer confirms "Job done" (no code), or the provider types the 4-digit code the customer reads out. */
    async confirmCompletion(orderId: string, code?: string): Promise<ApiResult<null>> {
      if (code !== undefined && !isCompletionCode(code)) return { ok: false, message: translate('err.wrongCode') };
      return call('confirm_completion', { p_order: orderId, p_code: code === undefined ? null : code.trim() });
    },
    markPaid: (orderId: string): Promise<ApiResult<null>> => call('mark_paid', { p_order: orderId }),
    confirmPayment: (orderId: string): Promise<ApiResult<null>> => call('confirm_payment', { p_order: orderId }),

    /** Only the customer who placed the order can read its code. */
    async completionCode(orderId: string): Promise<ApiResult<string | null>> {
      const { data, error } = await client.from('order_completion_codes').select('code').eq('order_id', orderId).maybeSingle();
      if (error) return failed(error);
      const parsed = CodeRowSchema.nullable().safeParse(data);
      return parsed.success ? ok(parsed.data?.code ?? null) : unexpected();
    },
    async reliability(vendorIds: readonly string[]): Promise<ApiResult<Reliability[]>> {
      if (vendorIds.length === 0) return ok([]);
      const { data, error } = await client.from('vendor_reliability').select('vendor_id, done_count, strike_count, score').in('vendor_id', [...vendorIds]);
      if (error) return failed(error);
      const parsed = z.array(ReliabilityRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toReliability)) : unexpected();
    },
    async orderRules(franchiseId?: string): Promise<ApiResult<OrderRules>> {
      const q = client.from('franchises').select('reschedule_window_minutes, no_show_grace_minutes, late_cancel_minutes');
      const { data, error } = await (franchiseId ? q.eq('id', franchiseId) : q).limit(1).maybeSingle();
      if (error) return failed(error);
      if (data === null) return ok(defaultOrderRules);
      const parsed = OrderRulesRowSchema.safeParse(data);
      return parsed.success ? ok(toOrderRules(parsed.data)) : unexpected();
    },
  };
};
export type TrustApi = ReturnType<typeof createTrustApi>;
'''
p.create("packages/supabase/src/trust.ts", TRUST_API)
p.create("packages/supabase/src/trust.test.ts", r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createTrustApi } from './trust';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (res: { data?: unknown; error?: { message: string } | null }) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => (prop === 'then' ? (r: (v: unknown) => void) => r(done) : (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); }),
  };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc: (n: string, a: unknown) => { spy('rpc', n, a); return Promise.resolve(done); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('trust api', () => {
  it('sends the new time as an ISO string', async () => {
    const { client, spy } = fake({});
    await createTrustApi(client).reschedule(ID, Date.UTC(2026, 11, 15, 3, 0));
    expect(spy).toHaveBeenCalledWith('rpc', 'reschedule_order', { p_order: ID, p_start: '2026-12-15T03:00:00.000Z' });
  });
  it('checks the code shape before asking the server', async () => {
    const { client, spy } = fake({});
    const api = createTrustApi(client);
    expect((await api.confirmCompletion(ID, '12')).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    await api.confirmCompletion(ID, ' 0427 ');
    expect(spy).toHaveBeenCalledWith('rpc', 'confirm_completion', { p_order: ID, p_code: '0427' });
    await api.confirmCompletion(ID);
    expect(spy).toHaveBeenCalledWith('rpc', 'confirm_completion', { p_order: ID, p_code: null });
  });
  it('maps server refusals to plain sentences', async () => {
    const r = await createTrustApi(fake({ error: { message: 'too late to reschedule' } }).client).reschedule(ID, 1);
    expect(r.ok).toBe(false);
    expect(!r.ok && r.message).not.toMatch(/too late to reschedule/);
  });
  it('reads the code and reliability', async () => {
    expect(await createTrustApi(fake({ data: { code: '0427' } }).client).completionCode(ID)).toEqual({ ok: true, data: '0427' });
    expect(await createTrustApi(fake({ data: null }).client).completionCode(ID)).toEqual({ ok: true, data: null });
    expect((await createTrustApi(fake({ data: { code: 'abcd' } }).client).completionCode(ID)).ok).toBe(false);
    const r = await createTrustApi(fake({ data: [{ vendor_id: ID, done_count: 4, strike_count: 1, score: 80 }] }).client).reliability([ID]);
    expect(r).toEqual({ ok: true, data: [{ vendorId: ID, doneCount: 4, strikeCount: 1, score: 80 }] });
    expect(await createTrustApi(fake({}).client).reliability([])).toEqual({ ok: true, data: [] });
  });
  it('falls back to the standard rules when none are readable', async () => {
    expect(await createTrustApi(fake({ data: null }).client).orderRules()).toEqual({ ok: true, data: { rescheduleWindowMinutes: 120, noShowGraceMinutes: 30, lateCancelMinutes: 120 } });
    const r = await createTrustApi(fake({ data: { reschedule_window_minutes: 60, no_show_grace_minutes: 15, late_cancel_minutes: 90 } }).client).orderRules();
    expect(r).toEqual({ ok: true, data: { rescheduleWindowMinutes: 60, noShowGraceMinutes: 15, lateCancelMinutes: 90 } });
  });
});
''')
p.replace_once("packages/supabase/src/index.ts", "export * from './platform';\n", "export * from './platform';\nexport * from './trust';\n")
H = "packages/supabase/src/hooks.ts"
p.replace_once(H, "import { createPlatformApi, type PlatformApi } from './platform';", "import { createPlatformApi, type PlatformApi } from './platform';\nimport { createTrustApi, type TrustApi } from './trust';")
p.replace_once(H, "platform: PlatformApi };", "platform: PlatformApi; trust: TrustApi };")
p.replace_once(H, "platform: createPlatformApi(client) } : null)", "platform: createPlatformApi(client), trust: createTrustApi(client) } : null)")

p.replace_once("packages/types/src/orderView.ts", "    [/^not allowed$/i, 'err.noAccess'],", """    [/too late to reschedule/i, 'err.tooLateReschedule'],
    [/only twice/i, 'err.rescheduleLimit'],
    [/only bookings with a time/i, 'err.noBooking'],
    [/no longer be changed/i, 'err.orderClosedChange'],
    [/cannot be reported as a no-show/i, 'err.noShowNotAllowed'],
    [/wait a little longer/i, 'err.noShowTooEarly'],
    [/wrong code/i, 'err.wrongCode'],
    [/not started yet/i, 'err.notStarted'],
    [/not marked this paid/i, 'err.notMarkedPaid'],
    [/^not allowed$/i, 'err.noAccess'],""")

rows = [
 ('err.tooLateReschedule','It is too late to change this booking time for free','เลยเวลาที่เปลี่ยนนัดได้ฟรีแล้ว'),
 ('err.rescheduleLimit','You can change the time only twice','เปลี่ยนเวลาได้เพียงสองครั้ง'),
 ('err.noBooking','Only bookings with a time can be rescheduled','เลื่อนได้เฉพาะคำสั่งที่จองเวลาไว้'),
 ('err.orderClosedChange','This order can no longer be changed','ไม่สามารถแก้ไขคำสั่งนี้ได้อีกแล้ว'),
 ('err.noShowNotAllowed','This order cannot be reported as a no-show','รายงานว่าผู้ให้บริการไม่มาไม่ได้สำหรับคำสั่งนี้'),
 ('err.noShowTooEarly','Please wait a little longer before reporting','กรุณารอสักครู่ก่อนรายงาน'),
 ('err.wrongCode','That code is not right. It has 4 digits','รหัสไม่ถูกต้อง รหัสมี 4 หลัก'),
 ('err.notStarted','The job has not started yet','งานยังไม่เริ่ม'),
 ('err.notMarkedPaid','The provider has not marked this paid yet','ผู้ให้บริการยังไม่ได้ทำเครื่องหมายว่าชำระแล้ว'),
 ('trust.title','Trust and safety','ความเชื่อมั่นและความปลอดภัย'),
 ('trust.reliability','Reliability {{score}}% ({{done}} done, {{strikes}} missed)','ความน่าเชื่อถือ {{score}}% (เสร็จ {{done}} พลาด {{strikes}})'),
 ('trust.reliability.new','New provider, no history yet','ผู้ให้บริการใหม่ ยังไม่มีประวัติ'),
 ('trust.code.title','Your completion code','รหัสยืนยันงานของคุณ'),
 ('trust.code.help','Give this code to the provider when they arrive. It shows you were there.','บอกรหัสนี้กับผู้ให้บริการเมื่อมาถึง เพื่อยืนยันว่าคุณอยู่ที่นั่น'),
 ('trust.done.customer','Job done','งานเสร็จแล้ว'),
 ('trust.done.confirmed','Completion confirmed','ยืนยันงานเสร็จแล้ว'),
 ('trust.done.byCode','Confirmed with the customer\'s code','ยืนยันด้วยรหัสของลูกค้า'),
 ('trust.done.byCustomer','Confirmed by the customer','ยืนยันโดยลูกค้า'),
 ('trust.code.enter','Customer\'s 4-digit code','รหัส 4 หลักของลูกค้า'),
 ('trust.code.submit','Confirm with code','ยืนยันด้วยรหัส'),
 ('trust.pay.mark','I received the payment','ฉันได้รับเงินแล้ว'),
 ('trust.pay.confirm','Confirm I paid','ยืนยันว่าฉันชำระแล้ว'),
 ('trust.pay.waiting','Waiting for the provider to mark this paid','รอผู้ให้บริการทำเครื่องหมายว่าชำระแล้ว'),
 ('trust.pay.marked','The provider marked this paid. Please confirm.','ผู้ให้บริการแจ้งว่าได้รับเงินแล้ว กรุณายืนยัน'),
 ('trust.pay.settled','Payment confirmed by both','ทั้งสองฝ่ายยืนยันการชำระเงินแล้ว'),
 ('trust.pay.vendorWaiting','Waiting for the customer to confirm','รอลูกค้ายืนยัน'),
 ('trust.noShow.report','The provider did not come','ผู้ให้บริการไม่มา'),
 ('trust.noShow.ask','Report that the provider did not come?','รายงานว่าผู้ให้บริการไม่มาหรือไม่'),
 ('trust.noShow.body','The order is cancelled, the provider gets a strike and you may receive coins.','คำสั่งจะถูกยกเลิก ผู้ให้บริการจะถูกบันทึกและคุณอาจได้รับเหรียญ'),
 ('trust.noShow.done','Reported. The order is cancelled.','รายงานแล้ว คำสั่งถูกยกเลิก'),
 ('trust.reschedule.title','Change the time','เปลี่ยนเวลานัด'),
 ('trust.reschedule.free','Free to change until {{minutes}} minutes before, up to 2 times.','เปลี่ยนได้ฟรีจนถึง {{minutes}} นาทีก่อนนัด สูงสุด 2 ครั้ง'),
 ('trust.reschedule.pickDay','Day','วัน'),
 ('trust.reschedule.pickTime','New time','เวลาใหม่'),
 ('trust.reschedule.none','No free times on this day','วันนี้ไม่มีเวลาว่าง'),
 ('trust.reschedule.save','Change time','เปลี่ยนเวลา'),
 ('trust.reschedule.done','The time was changed.','เปลี่ยนเวลาแล้ว'),
 ('trust.cancelled.noShow','Cancelled: the provider did not come','ยกเลิก: ผู้ให้บริการไม่มา'),
 ('trust.cancelled.vendor','Cancelled by the provider','ผู้ให้บริการยกเลิก'),
]
for k, en, th in rows: p.add(k, en, th)
p.finish()
print("\n".join(p.notes))
