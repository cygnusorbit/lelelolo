import { z } from 'zod';
import { getActiveLocale, labelMap } from '@lelelolo/i18n';
import { formatLocalDateTime, utcOffsetMinutes } from './booking';
import { activeTimeZone } from './countrySettings';
import { isUuid } from './domain';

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

const idOrNull = (v: unknown): string | null => (isUuid(v) ? v : null);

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
export const notificationTimeText = (ms: number, timeZone: string = activeTimeZone()): string => formatLocalDateTime(ms, utcOffsetMinutes(timeZone, ms));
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
