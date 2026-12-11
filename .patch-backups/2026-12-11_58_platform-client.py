"""Phase 9 (client): platform basics in the shared packages and both apps: notification centre, notification settings, block and report,
feedback and support, FAQ, analytics consent, data export, account deletion request.
Follows: packages/supabase api factories (reviews.ts), hooks.ts, packages/ui shared views (ReviewViews.tsx), slide toggles (rule 4), i18n catalog.
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_58_platform-client.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_58_platform-client")

TYPES = r'''import { z } from 'zod';
import { getActiveLocale, labelMap } from '@lelelolo/i18n';
import { DEFAULT_TIME_ZONE, formatLocalDateTime, utcOffsetMinutes } from './booking';

export type PlatformResult<T> = { ok: true; data: T } | { ok: false; message: string };

// ----- Notification centre -----
export const notificationKinds = ['orders', 'chat', 'alerts', 'promotions'] as const;
export type NotificationKind = (typeof notificationKinds)[number];

export const NotificationRowSchema = z.object({
  id: z.string().uuid(),
  kind: z.enum(notificationKinds),
  title: z.string(),
  body: z.string(),
  title_th: z.string().nullable(),
  body_th: z.string().nullable(),
  data: z.record(z.unknown()),
  read_at: z.string().nullable(),
  created_at: z.string(),
});

export type NotificationView = { id: string; kind: NotificationKind; title: string; body: string; orderId: string | null; conversationId: string | null; read: boolean; createdAtMs: number };

const idOrNull = (v: unknown): string | null => (typeof v === 'string' && z.string().uuid().safeParse(v).success ? v : null);

/** Text in the phone's language when a Thai version exists. Notifications never carry chat text, prices or places, so everything here is safe to show. */
export const toNotificationView = (row: z.infer<typeof NotificationRowSchema>): NotificationView => {
  const thai = getActiveLocale() === 'th';
  return {
    id: row.id, kind: row.kind,
    title: thai && row.title_th ? row.title_th : row.title,
    body: thai && row.body_th !== null ? row.body_th : row.body,
    orderId: idOrNull(row.data.orderId), conversationId: idOrNull(row.data.conversationId),
    read: row.read_at !== null, createdAtMs: Date.parse(row.created_at),
  };
};
export const notificationTimeText = (ms: number): string => formatLocalDateTime(ms, utcOffsetMinutes(DEFAULT_TIME_ZONE, ms));
export const unreadCount = (items: readonly NotificationView[]): number => items.filter((n) => !n.read).length;

export type NotificationPrefs = { orders: boolean; chat: boolean; alerts: boolean; promotions: boolean };
export const defaultNotificationPrefs: NotificationPrefs = { orders: true, chat: true, alerts: true, promotions: true };
export const NotificationPrefsRowSchema = z.object({ orders: z.boolean(), chat: z.boolean(), alerts: z.boolean(), promotions: z.boolean() });

// ----- Reports, feedback -----
export const reportReasons = ['spam', 'offensive', 'fake', 'unsafe', 'other'] as const;
export type ReportReason = (typeof reportReasons)[number];
export const reportReasonLabel = labelMap({ spam: 'plat.reason.spam', offensive: 'plat.reason.offensive', fake: 'plat.reason.fake', unsafe: 'plat.reason.unsafe', other: 'plat.reason.other' });
export type ReportTarget = 'user' | 'offer' | 'message';

export const feedbackKinds = ['feedback', 'support'] as const;
export type FeedbackKind = (typeof feedbackKinds)[number];
export const MAX_FEEDBACK = 2000;
/** The translation key of the problem, or null when the message can be sent. The server checks again. */
export const feedbackProblem = (message: string): 'err.msgEmpty' | 'err.msgLong' | null =>
  message.trim() === '' ? 'err.msgEmpty' : message.trim().length > MAX_FEEDBACK ? 'err.msgLong' : null;

// ----- Settings -----
export type Consents = { analytics: boolean };
export type BlockedPerson = { id: string };
export type DeletionState = { status: 'none' | 'requested'; requestedAtMs: number | null };

/** What the settings screen needs; the Supabase client implements it and tests can stand in for it. */
export type PlatformActions = {
  getPrefs(): Promise<PlatformResult<NotificationPrefs>>;
  setPrefs(prefs: NotificationPrefs): Promise<PlatformResult<null>>;
  getConsents(): Promise<PlatformResult<Consents>>;
  setConsents(analytics: boolean): Promise<PlatformResult<null>>;
  listBlocks(): Promise<PlatformResult<BlockedPerson[]>>;
  unblock(userId: string): Promise<PlatformResult<null>>;
  sendFeedback(kind: FeedbackKind, message: string, screen: string | null): Promise<PlatformResult<null>>;
  exportData(): Promise<PlatformResult<string>>;
  deletionStatus(): Promise<PlatformResult<DeletionState>>;
  requestDeletion(): Promise<PlatformResult<null>>;
  cancelDeletion(): Promise<PlatformResult<null>>;
};
'''

TYPES_TEST = r'''import { afterEach, describe, expect, it } from 'vitest';
import { createTranslator, setActiveTranslator } from '@lelelolo/i18n';
import { NotificationRowSchema, feedbackProblem, friendlyOrderError, reportReasonLabel, toNotificationView, unreadCount } from './index';

const THAI = /[฀-๿]/;
afterEach(() => setActiveTranslator('en', createTranslator('en')));
const ID = '123e4567-e89b-12d3-a456-426614174001';
const row = (over: Record<string, unknown> = {}) => ({ id: ID, kind: 'orders', title: 'Order accepted', body: '', title_th: 'ผู้ให้บริการรับคำสั่งแล้ว', body_th: '', data: { orderId: ID }, read_at: null, created_at: '2026-12-11T03:00:00Z', ...over });

describe('notifications', () => {
  it('reads English by default and Thai on a Thai phone, and finds the order to open', () => {
    const en = toNotificationView(NotificationRowSchema.parse(row()));
    expect(en).toMatchObject({ title: 'Order accepted', orderId: ID, conversationId: null, read: false });
    setActiveTranslator('th', createTranslator('th'));
    expect(toNotificationView(NotificationRowSchema.parse(row())).title).toMatch(THAI);
  });
  it('falls back to English when there is no Thai text, and ignores ids that are not ids', () => {
    setActiveTranslator('th', createTranslator('th'));
    const v = toNotificationView(NotificationRowSchema.parse(row({ title_th: null, body_th: null, data: { orderId: 'x; drop table', conversationId: ID } })));
    expect(v).toMatchObject({ title: 'Order accepted', orderId: null, conversationId: ID });
  });
  it('counts unread', () => {
    const items = [row(), row({ read_at: '2026-12-11T04:00:00Z' }), row()].map((r) => toNotificationView(NotificationRowSchema.parse(r)));
    expect(unreadCount(items)).toBe(2);
  });
  it('rejects a kind we do not know', () => {
    expect(NotificationRowSchema.safeParse(row({ kind: 'sms' })).success).toBe(false);
  });
});

describe('feedback and wording', () => {
  it('checks the message', () => {
    expect(feedbackProblem('   ')).toBe('err.msgEmpty');
    expect(feedbackProblem('x'.repeat(2001))).toBe('err.msgLong');
    expect(feedbackProblem('Hello')).toBeNull();
  });
  it('report reasons and new server errors are readable in both languages', () => {
    const errors = ['you cannot message this person', 'the message is empty', 'the message is too long', 'too many messages, try again later', 'you cannot block yourself', 'you cannot report yourself', 'target not found'];
    for (const e of errors) expect(friendlyOrderError(e)).not.toBe(friendlyOrderError('zzz unknown'));
    expect(reportReasonLabel.unsafe).toBe('Unsafe');
    setActiveTranslator('th', createTranslator('th'));
    for (const e of errors) expect(friendlyOrderError(e)).toMatch(THAI);
    expect(Object.values(reportReasonLabel).every((s) => THAI.test(s))).toBe(true);
  });
});
'''

API = r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  NotificationPrefsRowSchema, NotificationRowSchema, defaultNotificationPrefs, feedbackProblem, toNotificationView,
  type FeedbackKind, type NotificationPrefs, type NotificationView, type PlatformActions, type ReportReason, type ReportTarget,
} from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Notification centre, settings, safety (block, report), feedback, consent, data export and account deletion. Everything writes through database functions. */
export const createPlatformApi = (client: SupabaseClient) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };

  const api = {
    async listNotifications(limit = 50): Promise<ApiResult<NotificationView[]>> {
      const { data, error } = await client.from('notifications').select('id, kind, title, body, title_th, body_th, data, read_at, created_at').order('created_at', { ascending: false }).limit(limit);
      if (error) return failed(error);
      const parsed = z.array(NotificationRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toNotificationView)) : unexpected();
    },
    /** Marks the given notifications (or all, when no list is given) as read. */
    markRead: (ids?: readonly string[]): Promise<ApiResult<null>> => call('mark_notifications_read', { p_ids: ids ? [...ids] : null }),

    async getPrefs(): Promise<ApiResult<NotificationPrefs>> {
      const { data, error } = await client.from('notification_prefs').select('orders, chat, alerts, promotions').maybeSingle();
      if (error) return failed(error);
      if (data === null) return ok(defaultNotificationPrefs);
      const parsed = NotificationPrefsRowSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    setPrefs: (p: NotificationPrefs): Promise<ApiResult<null>> => call('set_notification_prefs', { p_orders: p.orders, p_chat: p.chat, p_alerts: p.alerts, p_promotions: p.promotions }),

    async getConsents(): Promise<ApiResult<{ analytics: boolean }>> {
      const { data, error } = await client.from('user_consents').select('analytics').maybeSingle();
      if (error) return failed(error);
      const parsed = z.object({ analytics: z.boolean() }).nullable().safeParse(data);
      return parsed.success ? ok({ analytics: parsed.data?.analytics ?? false }) : unexpected();
    },
    setConsents: (analytics: boolean): Promise<ApiResult<null>> => call('set_consents', { p_analytics: analytics, p_accept_terms: false }),

    async listBlocks(): Promise<ApiResult<{ id: string }[]>> {
      const { data, error } = await client.from('user_blocks').select('blocked_id').order('created_at');
      if (error) return failed(error);
      const parsed = z.array(z.object({ blocked_id: z.string().uuid() })).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => ({ id: r.blocked_id }))) : unexpected();
    },
    blockUser: (userId: string): Promise<ApiResult<null>> => call('block_user', { p_user: userId }),
    unblock: (userId: string): Promise<ApiResult<null>> => call('unblock_user', { p_user: userId }),

    reportContent: (type: ReportTarget, targetId: string, reason: ReportReason, note = ''): Promise<ApiResult<null>> =>
      call('report_content', { p_type: type, p_target: targetId, p_reason: reason, p_note: note.trim() === '' ? null : note.trim() }),

    async sendFeedback(kind: FeedbackKind, message: string, screen: string | null, app: 'customer' | 'vendor' | null = null): Promise<ApiResult<null>> {
      const problem = feedbackProblem(message);
      if (problem) return { ok: false, message: translate(problem, problem === 'err.msgLong' ? undefined : undefined) };
      return call('send_feedback', { p_kind: kind, p_message: message.trim(), p_screen: screen, p_app: app });
    },

    /** The person's own data as readable JSON text (PDPA). */
    async exportData(): Promise<ApiResult<string>> {
      const { data, error } = await client.rpc('export_my_data');
      if (error) return failed(error);
      return data === null || typeof data !== 'object' ? unexpected() : ok(JSON.stringify(data, null, 2));
    },

    async deletionStatus(): Promise<ApiResult<{ status: 'none' | 'requested'; requestedAtMs: number | null }>> {
      const { data, error } = await client.from('deletion_requests').select('status, requested_at').maybeSingle();
      if (error) return failed(error);
      const parsed = z.object({ status: z.string(), requested_at: z.string() }).nullable().safeParse(data);
      if (!parsed.success) return unexpected();
      return ok(parsed.data !== null && parsed.data.status === 'requested' ? { status: 'requested', requestedAtMs: Date.parse(parsed.data.requested_at) } : { status: 'none', requestedAtMs: null });
    },
    requestDeletion: (): Promise<ApiResult<null>> => call('request_account_deletion'),
    cancelDeletion: (): Promise<ApiResult<null>> => call('cancel_account_deletion'),
  };
  return api;
};

export type PlatformApi = ReturnType<typeof createPlatformApi>;

/** Compile-time check that the client covers everything the settings screen needs. */
export const asPlatformActions = (api: PlatformApi): PlatformActions => ({
  ...api,
  sendFeedback: (kind, message, screen) => api.sendFeedback(kind, message, screen),
});
'''

API_TEST = r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createPlatformApi } from './platform';

const ID = '123e4567-e89b-12d3-a456-426614174001';
type Res = { data?: unknown; error?: { message: string } | null };
const fake = (res: Res) => {
  const spy = vi.fn();
  const done = { data: res.data ?? null, error: res.error ?? null };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = {
    get: (_t, prop: string) => {
      if (prop === 'then') return (r: (v: unknown) => void) => r(done);
      return (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); };
    },
  };
  const rpc = (name: string, args: unknown) => { spy('rpc', name, args); return Promise.resolve(done); };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc } as unknown as SupabaseClient;
  return { client, spy };
};

describe('platform api', () => {
  it('lists notifications in the person\'s language and ids to open', async () => {
    const { client } = fake({ data: [{ id: ID, kind: 'chat', title: 'New message', body: '', title_th: null, body_th: null, data: { conversationId: ID }, read_at: null, created_at: '2026-12-11T03:00:00Z' }] });
    const r = await createPlatformApi(client).listNotifications();
    expect(r.ok && r.data[0]).toMatchObject({ kind: 'chat', conversationId: ID, read: false });
  });
  it('treats a row it cannot read as a plain error', async () => {
    const { client } = fake({ data: [{ id: 'nope' }] });
    expect((await createPlatformApi(client).listNotifications()).ok).toBe(false);
  });
  it('marks all or some as read', async () => {
    const a = fake({ data: 1 });
    await createPlatformApi(a.client).markRead();
    expect(a.spy).toHaveBeenCalledWith('rpc', 'mark_notifications_read', { p_ids: null });
    await createPlatformApi(a.client).markRead([ID]);
    expect(a.spy).toHaveBeenCalledWith('rpc', 'mark_notifications_read', { p_ids: [ID] });
  });
  it('uses all-on settings until the person changes something', async () => {
    expect(await createPlatformApi(fake({ data: null }).client).getPrefs()).toEqual({ ok: true, data: { orders: true, chat: true, alerts: true, promotions: true } });
    const { client, spy } = fake({ data: null });
    await createPlatformApi(client).setPrefs({ orders: true, chat: false, alerts: true, promotions: false });
    expect(spy).toHaveBeenCalledWith('rpc', 'set_notification_prefs', { p_orders: true, p_chat: false, p_alerts: true, p_promotions: false });
  });
  it('analytics consent defaults to off', async () => {
    expect(await createPlatformApi(fake({ data: null }).client).getConsents()).toEqual({ ok: true, data: { analytics: false } });
    expect(await createPlatformApi(fake({ data: { analytics: true } }).client).getConsents()).toEqual({ ok: true, data: { analytics: true } });
  });
  it('blocks, unblocks and lists', async () => {
    const { client, spy } = fake({ data: [{ blocked_id: ID }] });
    const api = createPlatformApi(client);
    await api.blockUser(ID);
    await api.unblock(ID);
    expect(spy).toHaveBeenCalledWith('rpc', 'block_user', { p_user: ID });
    expect(spy).toHaveBeenCalledWith('rpc', 'unblock_user', { p_user: ID });
    expect(await api.listBlocks()).toEqual({ ok: true, data: [{ id: ID }] });
  });
  it('reports with a trimmed note and maps a server refusal to a sentence', async () => {
    const { client, spy } = fake({ data: null });
    await createPlatformApi(client).reportContent('offer', ID, 'spam', '  ');
    expect(spy).toHaveBeenCalledWith('rpc', 'report_content', { p_type: 'offer', p_target: ID, p_reason: 'spam', p_note: null });
    const bad = fake({ error: { message: 'you cannot report yourself' } });
    expect((await createPlatformApi(bad.client).reportContent('user', ID, 'spam')).ok).toBe(false);
  });
  it('checks feedback before sending', async () => {
    const { client, spy } = fake({ data: ID });
    const api = createPlatformApi(client);
    expect(await api.sendFeedback('support', '   ', 'orders')).toEqual({ ok: false, message: 'Write a message first' });
    expect(spy).not.toHaveBeenCalled();
    await api.sendFeedback('support', ' help ', 'orders', 'customer');
    expect(spy).toHaveBeenCalledWith('rpc', 'send_feedback', { p_kind: 'support', p_message: 'help', p_screen: 'orders', p_app: 'customer' });
  });
  it('exports as readable JSON text', async () => {
    const r = await createPlatformApi(fake({ data: { profile: { display_name: 'A' } } }).client).exportData();
    expect(r.ok && JSON.parse(r.data)).toEqual({ profile: { display_name: 'A' } });
    expect((await createPlatformApi(fake({ data: null }).client).exportData()).ok).toBe(false);
  });
  it('reads deletion status and requests or cancels', async () => {
    expect(await createPlatformApi(fake({ data: null }).client).deletionStatus()).toEqual({ ok: true, data: { status: 'none', requestedAtMs: null } });
    const asked = await createPlatformApi(fake({ data: { status: 'requested', requested_at: '2026-12-11T03:00:00Z' } }).client).deletionStatus();
    expect(asked).toEqual({ ok: true, data: { status: 'requested', requestedAtMs: Date.parse('2026-12-11T03:00:00Z') } });
    const cancelled = await createPlatformApi(fake({ data: { status: 'cancelled', requested_at: '2026-12-11T03:00:00Z' } }).client).deletionStatus();
    expect(cancelled).toEqual({ ok: true, data: { status: 'none', requestedAtMs: null } });
    const { client, spy } = fake({ data: null });
    await createPlatformApi(client).requestDeletion();
    await createPlatformApi(client).cancelDeletion();
    expect(spy).toHaveBeenCalledWith('rpc', 'request_account_deletion', undefined);
    expect(spy).toHaveBeenCalledWith('rpc', 'cancel_account_deletion', undefined);
  });
});
'''

p.create("packages/types/src/platform.ts", TYPES)
p.create("packages/types/src/platform.test.ts", TYPES_TEST)
p.create("packages/supabase/src/platform.ts", API)
p.create("packages/supabase/src/platform.test.ts", API_TEST)
p.replace_once("packages/types/src/index.ts", "export * from './reviews';\n", "export * from './reviews';\nexport * from './platform';\n")
p.replace_once("packages/supabase/src/index.ts", "export * from './reviews';\n", "export * from './reviews';\nexport * from './platform';\n")

# error wording
p.replace_once("packages/types/src/orderView.ts", "    [/^not allowed$/i, 'err.noAccess'],\n  ];", """    [/you cannot message this person/i, 'err.cannotMessage'],
    [/the message is empty/i, 'err.msgEmpty'],
    [/the message is too long/i, 'err.msgLong'],
    [/too many messages/i, 'err.tooManyMessages'],
    [/you cannot block yourself|you cannot report yourself/i, 'err.selfAction'],
    [/target not found/i, 'err.targetGone'],
    [/^not allowed$/i, 'err.noAccess'],
  ];""")

# hooks
H = "packages/supabase/src/hooks.ts"
p.replace_once(H, "import { createReviewsApi,", "import { createPlatformApi, type PlatformApi } from './platform';\nimport { createReviewsApi,")
p.replace_once(H, "reviews: ReviewsApi };", "reviews: ReviewsApi; platform: PlatformApi };")
p.replace_once(H, "reviews: createReviewsApi(client) } : null), [client]);", "reviews: createReviewsApi(client), platform: createPlatformApi(client) } : null), [client]);")
p.replace_once(H, "import { emptyRatingStats, seedCategories,", "import { emptyRatingStats, seedCategories, unreadCount, type NotificationView,")
p.replace_once(H, "  /** All orders I can see, refreshed live. */", r'''  /** My notification centre, newest first, with the number not read yet. Reloads when the screen opens and on demand. */
  const useNotifications = () => {
    const apis = useApis();
    const [items, setItems] = useState<NotificationView[] | null>(null);
    const [error, setError] = useState<string | null>(null);
    const reload = useCallback(async () => {
      if (!apis) return;
      const r = await apis.platform.listNotifications();
      if (r.ok) { setItems(r.data); setError(null); } else setError(r.message);
    }, [apis]);
    useEffect(() => { void reload(); }, [reload]);
    const markAllRead = useCallback(async () => {
      if (!apis) return;
      const r = await apis.platform.markRead();
      if (r.ok) setItems((cur) => (cur ? cur.map((n) => ({ ...n, read: true })) : cur)); else setError(r.message);
    }, [apis]);
    return { items, unread: items ? unreadCount(items) : 0, error, reload, markAllRead };
  };

  /** All orders I can see, refreshed live. */''')
p.replace_once(H, "  return { useApis, useVendorReviews, useShopReviews, useOrders,", "  return { useApis, useNotifications, useVendorReviews, useShopReviews, useOrders,")
p.replace_once("apps/customer/src/state/session.ts", "useOrderPhotos, useVendorReviews } = kit;", "useOrderPhotos, useVendorReviews, useNotifications } = kit;")
p.replace_once("apps/vendor/src/state/AuthProvider.tsx", "useCategories, useShopReviews } = kit;", "useCategories, useShopReviews, useNotifications } = kit;")

# ---------- i18n ----------
add = p.add
rows = [
 ('plat.settings','Settings','ตั้งค่า'),('plat.notifications','Notifications','การแจ้งเตือน'),
 ('plat.notif.empty','No notifications yet.','ยังไม่มีการแจ้งเตือน'),('plat.notif.markAll','Mark all as read','ทำเครื่องหมายว่าอ่านทั้งหมด'),
 ('plat.notif.settings','Phone notifications','การแจ้งเตือนบนโทรศัพท์'),
 ('plat.notif.orders','Orders and bookings','คำสั่งซื้อและการจอง'),('plat.notif.chat','Chat messages','ข้อความแชท'),
 ('plat.notif.alerts','Alerts','การแจ้งเตือนพิเศษ'),('plat.notif.promotions','Offers and news','ข้อเสนอและข่าวสาร'),
 ('plat.notif.note','Switching a type off stops phone pushes for it. It still shows in the notification list.','การปิดประเภทใดจะหยุดการแจ้งเตือนบนโทรศัพท์ แต่ยังแสดงในรายการแจ้งเตือน'),
 ('plat.privacy','Privacy and data','ความเป็นส่วนตัวและข้อมูล'),
 ('plat.analytics','Share anonymous usage to help improve the app','แชร์ข้อมูลการใช้งานแบบไม่ระบุตัวตนเพื่อช่วยปรับปรุงแอป'),
 ('plat.privacyNote','We collect only what the app needs to work, and never store the place you search from. The full privacy policy and terms will be published before the public launch.','เราเก็บเฉพาะข้อมูลที่แอปจำเป็นต้องใช้ และไม่เก็บตำแหน่งที่คุณใช้ค้นหา นโยบายความเป็นส่วนตัวและข้อกำหนดฉบับเต็มจะเผยแพร่ก่อนเปิดตัวสู่สาธารณะ'),
 ('plat.export','Share a copy of my data','แชร์สำเนาข้อมูลของฉัน'),
 ('plat.delete.title','Delete my account','ลบบัญชีของฉัน'),('plat.delete.ask','Delete your account?','ลบบัญชีของคุณหรือไม่'),
 ('plat.delete.body','We will remove your account and personal data. A shop disappears from the map right away. You can cancel until our team finishes.','เราจะลบบัญชีและข้อมูลส่วนตัวของคุณ ร้านจะหายจากแผนที่ทันที คุณยกเลิกได้จนกว่าทีมงานจะดำเนินการเสร็จ'),
 ('plat.delete.requested','Deletion requested. You can cancel it until our team finishes.','ส่งคำขอลบแล้ว คุณยกเลิกได้จนกว่าทีมงานจะดำเนินการเสร็จ'),
 ('plat.delete.cancel','Cancel deletion','ยกเลิกการลบ'),
 ('plat.blocked','Blocked people','คนที่ถูกบล็อก'),('plat.blocked.none','You have not blocked anyone.','คุณยังไม่ได้บล็อกใคร'),
 ('plat.blocked.person','Blocked person {{n}}','คนที่ถูกบล็อก {{n}}'),('plat.unblock','Unblock','เลิกบล็อก'),
 ('plat.feedback.title','Feedback and help','ข้อเสนอแนะและความช่วยเหลือ'),
 ('plat.feedback.feedback','Feedback','ข้อเสนอแนะ'),('plat.feedback.support','I need help','ฉันต้องการความช่วยเหลือ'),
 ('plat.feedback.message','Your message','ข้อความของคุณ'),('plat.feedback.send','Send message','ส่งข้อความ'),
 ('plat.feedback.thanks','Thank you! We read every message.','ขอบคุณ เราอ่านทุกข้อความ'),
 ('plat.help','Help','ความช่วยเหลือ'),
 ('plat.beta','Beta: features and prices may change. Paid plans come later.','เบต้า: ฟีเจอร์และราคาอาจเปลี่ยนแปลง แผนแบบชำระเงินจะมาทีหลัง'),
 ('plat.language','Language','ภาษา'),
 ('plat.safety.title','Report or block','รายงานหรือบล็อก'),('plat.safety.report','Report this person','รายงานผู้ใช้นี้'),
 ('plat.safety.why','What is the problem?','เกิดปัญหาอะไร'),('plat.safety.reported','Thank you, our team will review your report.','ขอบคุณ ทีมงานจะตรวจสอบรายงานของคุณ'),
 ('plat.safety.block','Block this person','บล็อกผู้ใช้นี้'),('plat.safety.blockAsk','Block this person?','บล็อกผู้ใช้นี้หรือไม่'),
 ('plat.safety.blockBody','You will not be able to message each other. You can undo this in Settings.','คุณและเขาจะส่งข้อความหากันไม่ได้ ยกเลิกได้ในตั้งค่า'),
 ('plat.safety.blocked','Blocked. You can undo this in Settings.','บล็อกแล้ว ยกเลิกได้ในตั้งค่า'),
 ('plat.reason.spam','Spam','สแปม'),('plat.reason.offensive','Offensive','ไม่สุภาพ'),('plat.reason.fake','Fake or misleading','ปลอมหรือหลอกลวง'),
 ('plat.reason.unsafe','Unsafe','ไม่ปลอดภัย'),('plat.reason.other','Something else','อื่น ๆ'),
 ('plat.faq.1.q','How do I book a service?','จองบริการอย่างไร'),
 ('plat.faq.1.a','Find a provider on the map, choose services and a time, then place the order. The price is locked when you order.','ค้นหาผู้ให้บริการบนแผนที่ เลือกบริการและเวลา แล้วกดสั่ง ราคาจะถูกล็อกเมื่อสั่ง'),
 ('plat.faq.2.q','What if the provider asks for extra money?','ถ้าผู้ให้บริการขอเงินเพิ่ม'),
 ('plat.faq.2.a','Extra charges must be proposed in the app and you approve or decline each one. Nothing is added without your answer.','ค่าใช้จ่ายเพิ่มต้องเสนอในแอป และคุณอนุมัติหรือปฏิเสธได้ทุกรายการ จะไม่มีการเพิ่มโดยที่คุณไม่ตอบ'),
 ('plat.faq.3.q','Who can see my location?','ใครเห็นตำแหน่งของฉันได้บ้าง'),
 ('plat.faq.3.a','Only a rough area is shown to providers before they accept. A provider shares their live position only between "On my way" and "Arrived".','ผู้ให้บริการเห็นเพียงพื้นที่คร่าว ๆ ก่อนรับงาน และจะแชร์ตำแหน่งสดเฉพาะช่วงตั้งแต่ "กำลังไป" ถึง "ถึงแล้ว"'),
 ('plat.faq.4.q','How do payments work?','การชำระเงินทำงานอย่างไร'),
 ('plat.faq.4.a','During the beta you pay the provider directly (cash, bank transfer or PromptPay). In-app payment comes later.','ช่วงเบต้าคุณชำระเงินกับผู้ให้บริการโดยตรง (เงินสด โอน หรือพร้อมเพย์) การชำระในแอปจะมาทีหลัง'),
 ('plat.faq.5.q','How do I report a problem or a person?','รายงานปัญหาหรือผู้ใช้อย่างไร'),
 ('plat.faq.5.a','Open the order and use "Report or block". You can also send us a message below.','เปิดคำสั่งซื้อแล้วใช้ "รายงานหรือบล็อก" หรือส่งข้อความถึงเราด้านล่าง'),
 ('plat.faq.6.q','How do I delete my account?','ลบบัญชีของฉันอย่างไร'),
 ('plat.faq.6.a','Use "Delete my account" in Settings. Our team finishes it, and you can cancel before then.','ใช้ "ลบบัญชีของฉัน" ในตั้งค่า ทีมงานจะดำเนินการให้เสร็จ และคุณยกเลิกได้ก่อนหน้านั้น'),
 ('err.cannotMessage','You cannot message this person','คุณส่งข้อความถึงผู้ใช้นี้ไม่ได้'),
 ('err.msgEmpty','Write a message first','เขียนข้อความก่อน'),('err.msgLong','The message is too long','ข้อความยาวเกินไป'),
 ('err.tooManyMessages','Too many messages. Please try again later','ส่งข้อความมากเกินไป กรุณาลองใหม่ภายหลัง'),
 ('err.selfAction','That is not possible for your own account','ทำกับบัญชีของคุณเองไม่ได้'),
 ('err.targetGone','That item is no longer there','ไม่พบรายการนั้นแล้ว'),
]
for k, en, th in rows:
    add(k, en, th)
p.finish()
print("\n".join(p.notes) if p.notes else "ok")
