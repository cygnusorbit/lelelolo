import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  NotificationPrefsRowSchema, NotificationRowSchema, PaymentMethodSchema, defaultNotificationPrefs, feedbackProblem, toNotificationView,
  type PaymentMethodValue,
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
    /** The payment methods the Master has switched on (cash only at first launch). Open to everyone, signed in or not. */
    async enabledPaymentMethods(): Promise<ApiResult<PaymentMethodValue[]>> {
      const { data, error } = await client.rpc('enabled_payment_methods');
      if (error) return failed(error);
      const parsed = z.array(PaymentMethodSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    async listNotifications(limit = 50): Promise<ApiResult<NotificationView[]>> {
      const { data, error } = await client.from('notifications').select('id, kind, title, body, title_th, body_th, data, read_at, created_at').order('created_at', { ascending: false }).limit(limit);
      if (error) return failed(error);
      const parsed = z.array(NotificationRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toNotificationView)) : unexpected();
    },
    /** Marks the given notifications (or all, when no list is given) as read. */
    deleteNotification: (id: string): Promise<ApiResult<null>> => call('delete_my_notification', { p_id: id }),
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
    /** Saves that the person accepted the terms, together with their analytics choice. Used once, when the first-run choices reach the server. */
    acceptTerms: (analytics: boolean): Promise<ApiResult<null>> => call('set_consents', { p_analytics: analytics, p_accept_terms: true }),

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
