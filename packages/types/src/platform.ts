import { z } from 'zod';
import { getContentLanguage, labelMap } from '@lelelolo/i18n';
import { translatedFor, type TranslatedTexts } from './contentTexts';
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
  data: z.record(z.unknown()),
  read_at: z.string().nullable(),
  created_at: z.string(),
});

export type NotificationView = { id: string; kind: NotificationKind; title: string; body: string; orderId: string | null; conversationId: string | null; read: boolean; createdAtMs: number };

const idOrNull = (v: unknown): string | null => (isUuid(v) ? v : null);

/** The notice a notification came from, when it came from one (its translations are looked up by this id). */
export const noticeIdOf = (row: z.infer<typeof NotificationRowSchema>): string | null => idOrNull(row.data.noticeId);

/** The message template a notification came from, when it came from one (its text in the person's language is looked up by this key). */
export const messageKeyOf = (row: z.infer<typeof NotificationRowSchema>): string | null => (typeof row.data.messageKey === 'string' && row.data.messageKey !== '' ? row.data.messageKey : null);

/** What the database returns for one template notification in the person's language (public.my_notification_texts). */
export const MessageTextRowSchema = z.object({ id: z.string().uuid(), title: z.string(), body: z.string() });
export type MessageText = { title: string; body: string };

/** Text in the phone's language when a version exists (the message template's text, else the notice's translation, else English). Notifications never carry chat text, prices or places, so everything here is safe to show. */
export const toNotificationView = (row: z.infer<typeof NotificationRowSchema>, translated?: TranslatedTexts, language: string = getContentLanguage(), message?: MessageText): NotificationView => {
  const other = translatedFor(language, translated);
  return {
    id: row.id, kind: row.kind,
    title: message?.title || other?.title || row.title,
    body: message ? message.body : other?.body || row.body,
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
