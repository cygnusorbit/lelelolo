import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  CampaignRowSchema, CampaignSettingsSchema, FunnelSchema, InviteViewSchema, QueuedMessageSchema, UploadResultSchema, batchPeople, parseCampaignDraft, sumUploads, toInviteView,
  type CampaignDraft, type CampaignRow, type CampaignSettings, type CsvPerson, type Funnel, type InviteView, type QueuedMessage, type UploadResult,
} from '@lelelolo/types';
import { failed, ok, unexpected, type ApiResult } from './result';

const CAMPAIGN_COLUMNS = 'id, franchise_id, name, channel, language, status, send_at, created_at';

/** Invitation campaigns (migration 0025). Everything is written through database functions; the tables are read-only. */
export const createCampaignApi = (client: SupabaseClient) => {
  const callText = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<string>> => {
    const { data, error } = await client.rpc(fn, args);
    if (error) return failed(error);
    return typeof data === 'string' ? ok(data) : unexpected();
  };
  const call = async (fn: string, args: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    async list(franchiseId: string): Promise<ApiResult<CampaignRow[]>> {
      const { data, error } = await client.from('invite_campaigns').select(CAMPAIGN_COLUMNS).eq('franchise_id', franchiseId).order('created_at', { ascending: false });
      if (error) return failed(error);
      const parsed = z.array(CampaignRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    create(franchiseId: string, draft: CampaignDraft): Promise<ApiResult<string>> {
      const parsed = parseCampaignDraft(draft);
      return parsed.ok ? callText('create_campaign', { p_franchise: franchiseId, ...parsed.args }) : Promise.resolve(unexpected());
    },
    /** Uploads in batches of 500 and adds the counts together. Stops at the first batch the database refuses. */
    async addPeople(campaignId: string, people: readonly CsvPerson[], consentSource: string): Promise<ApiResult<UploadResult>> {
      const done: UploadResult[] = [];
      for (const rows of batchPeople(people)) {
        const { data, error } = await client.rpc('add_campaign_recipients', { p_campaign: campaignId, p_rows: rows, p_consent_source: consentSource.trim() });
        if (error) return failed(error);
        const parsed = UploadResultSchema.safeParse(data);
        if (!parsed.success) return unexpected();
        done.push(parsed.data);
      }
      return ok(sumUploads(done));
    },
    stop: (campaignId: string): Promise<ApiResult<null>> => call('stop_campaign', { p_campaign: campaignId }),
    async funnel(campaignId: string): Promise<ApiResult<Funnel>> {
      const { data, error } = await client.rpc('campaign_funnel', { p_campaign: campaignId });
      if (error) return failed(error);
      const parsed = FunnelSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** Messages that are due now and not yet sent, oldest first, for the franchise to send by hand. */
    async readyToSend(franchiseId: string, limit = 200): Promise<ApiResult<QueuedMessage[]>> {
      const { data, error } = await client.from('campaign_messages').select('id, campaign_id, step, channel, contact, body, due_at')
        .eq('franchise_id', franchiseId).eq('status', 'queued').lte('due_at', new Date().toISOString()).order('due_at').limit(limit);
      if (error) return failed(error);
      const parsed = z.array(QueuedMessageSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    async markSent(ids: readonly string[]): Promise<ApiResult<number>> {
      const { data, error } = await client.rpc('mark_messages_sent', { p_ids: ids });
      if (error) return failed(error);
      return typeof data === 'number' ? ok(data) : unexpected();
    },
    addDoNotContact: (contact: string): Promise<ApiResult<null>> => call('add_do_not_contact', { p_contact: contact }),
    createPoster: (franchiseId: string, label: string): Promise<ApiResult<string>> => callText('create_poster', { p_franchise: franchiseId, p_label: label.trim() }),

    async settings(): Promise<ApiResult<CampaignSettings>> {
      const { data, error } = await client.from('campaign_settings').select('link_base, cap_per_30_days, reminder_after_days, nudge_after_days').maybeSingle();
      if (error) return failed(error);
      const parsed = CampaignSettingsSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    saveSettings: (s: CampaignSettings): Promise<ApiResult<null>> =>
      call('set_campaign_settings', { p_link_base: s.link_base.trim(), p_cap: s.cap_per_30_days, p_reminder_days: s.reminder_after_days, p_nudge_days: s.nudge_after_days }),

    /** Public: opens an invitation link. A bad link comes back as valid=false, never an error. */
    async openInvite(token: string): Promise<ApiResult<InviteView>> {
      const { data, error } = await client.rpc('open_invite', { p_token: token });
      if (error) return failed(error);
      const parsed = InviteViewSchema.safeParse(data);
      return parsed.success ? ok(toInviteView(parsed.data)) : unexpected();
    },
    optOutInvite: (token: string): Promise<ApiResult<null>> => call('opt_out_invite', { p_token: token }),
    /** A signed-in provider claims the invitation they opened. */
    claimInvite: (token: string): Promise<ApiResult<null>> => call('claim_invite', { p_token: token }),
  };
};
export type CampaignApi = ReturnType<typeof createCampaignApi>;
