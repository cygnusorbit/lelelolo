import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  HandymanInviteRowSchema, LeaderRowSchema, MemberRowSchema, MyRankingRowSchema, MemberTierSchema, ProgressRowSchema, RewardRowSchema, handymanProblem, inviteKind, normaliseInviteCode, toProgress, toRewardView,
  type HandymanDraft, type HandymanInviteView, type LeaderEntry, type Member, type MyRanking, type MemberTier, type Progress, type RewardView, type RewardsActions,
} from '@lelelolo/types';
import { translate } from '@lelelolo/i18n';
import { failed, ok, unexpected, type ApiResult } from './result';

/** Rewards you can see, invites, disputes and the "nobody offers this yet" log. Everything writes through database functions. */
export const createRewardsApi = (client: SupabaseClient) => {
  const call = async (fn: string, args?: Record<string, unknown>): Promise<ApiResult<null>> => {
    const { error } = await client.rpc(fn, args);
    return error ? failed(error) : ok(null);
  };
  return {
    async progress(): Promise<ApiResult<Progress>> {
      const { data, error } = await client.rpc('my_progress');
      if (error) return failed(error);
      const parsed = ProgressRowSchema.safeParse(data);
      return parsed.success ? ok(toProgress(parsed.data)) : unexpected();
    },
    async member(): Promise<ApiResult<Member>> {
      const { data, error } = await client.rpc('my_member');
      if (error) return failed(error);
      const parsed = MemberRowSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** My ranking: the signed-in Vendor's own score, place, status and points per part. */
    async myRanking(): Promise<ApiResult<MyRanking>> {
      const { data, error } = await client.rpc('my_ranking');
      if (error) return failed(error);
      const parsed = MyRankingRowSchema.safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    /** The Leaderboard: best-rated vendors, optionally for one category and/or one territory (franchise). No limit means the Master's leaderboard size. */
    async leaderboard(categoryId: string | null, franchiseId: string | null, limit: number | null = null): Promise<ApiResult<LeaderEntry[]>> {
      const { data, error } = await client.rpc('leaderboard', { p_category: categoryId, p_franchise: franchiseId, p_limit: limit });
      if (error) return failed(error);
      const parsed = z.array(LeaderRowSchema).safeParse(data);
      if (!parsed.success) return unexpected();
      // Thumbnails: one extra read of the shops' photo paths. If it fails the list still shows, without pictures.
      const photos = new Map<string, string | null>();
      if (parsed.data.length > 0) {
        const { data: shops } = await client.from('vendors').select('id, profile_photo_path').in('id', parsed.data.map((r) => r.vendor_id));
        const shopRows = z.array(z.object({ id: z.string(), profile_photo_path: z.string().nullable() })).safeParse(shops);
        if (shopRows.success) shopRows.data.forEach((s) => photos.set(s.id, s.profile_photo_path));
      }
      return ok(parsed.data.map((r) => ({ ...r, photoPath: photos.get(r.vendor_id) ?? null })));
    },
    /** The territory (franchise) of the signed-in customer, for the Leaderboard's "My territory" switch. null when signed out or without one. */
    async myTerritory(): Promise<ApiResult<string | null>> {
      const { data: auth, error: authError } = await client.auth.getUser();
      if (authError || !auth.user) return ok(null);
      const { data, error } = await client.from('profiles').select('franchise_id').eq('id', auth.user.id).maybeSingle();
      if (error) return failed(error);
      const parsed = z.object({ franchise_id: z.string().uuid().nullable() }).nullable().safeParse(data);
      return parsed.success ? ok(parsed.data?.franchise_id ?? null) : unexpected();
    },
    async tiers(): Promise<ApiResult<MemberTier[]>> {
      const { data, error } = await client.from('member_tiers').select('from_level, name_en, name_th, benefits_en, benefits_th').order('from_level');
      if (error) return failed(error);
      const parsed = z.array(MemberTierSchema).safeParse(data);
      return parsed.success ? ok(parsed.data) : unexpected();
    },
    async history(limit = 50): Promise<ApiResult<RewardView[]>> {
      const { data, error } = await client.rpc('my_rewards', { p_limit: limit });
      if (error) return failed(error);
      const parsed = z.array(RewardRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map(toRewardView)) : unexpected();
    },
    /** Rewards earned since the person last looked: for the pop-up. */
    async unseen(): Promise<ApiResult<RewardView[]>> {
      const { data, error } = await client.rpc('my_unseen_rewards');
      if (error) return failed(error);
      const parsed = z.array(z.object({ id: z.string().uuid(), amount: z.number().int(), xp: z.number().int(), reason: z.string() })).safeParse(data);
      if (!parsed.success) return unexpected();
      return ok(parsed.data.map((r) => toRewardView({ ...r, status: 'granted', release_at: null, created_at: new Date().toISOString(), seen: false })));
    },
    markSeen: (ids: readonly string[]): Promise<ApiResult<null>> => (ids.length === 0 ? Promise.resolve(ok(null)) : call('mark_rewards_seen', { p_ids: [...ids] })),

    async myInviteCode(): Promise<ApiResult<string>> {
      const { data, error } = await client.rpc('my_invite_code');
      if (error) return failed(error);
      return typeof data === 'string' ? ok(data) : unexpected();
    },
    /** A new vendor enters a code: a colleague's invite code, or the code from a customer's "Invite your handyman". */
    async redeemInvite(raw: string): Promise<ApiResult<{ kind: 'vendor' | 'handyman'; draft: { name: string; service: string } | null }>> {
      const kind = inviteKind(raw);
      if (kind === null) return { ok: false, message: translate('rewards.err.code') };
      const code = normaliseInviteCode(raw);
      if (kind === 'vendor') {
        const r = await call('use_invite_code', { p_code: code });
        return r.ok ? ok({ kind, draft: null }) : r;
      }
      const { data, error } = await client.rpc('claim_handyman_invite', { p_code: code });
      if (error) return failed(error);
      const parsed = z.object({ name: z.string(), service: z.string() }).safeParse(data);
      return parsed.success ? ok({ kind, draft: parsed.data }) : unexpected();
    },
    async inviteHandyman(draft: HandymanDraft): Promise<ApiResult<string>> {
      const problem = handymanProblem(draft);
      if (problem) return { ok: false, message: translate(problem) };
      const { data, error } = await client.rpc('invite_handyman', { p_name: draft.name.trim(), p_phone: draft.phone.trim(), p_service: draft.service.trim() });
      if (error) return failed(error);
      return typeof data === 'string' ? ok(data) : unexpected();
    },
    async myHandymanInvites(): Promise<ApiResult<HandymanInviteView[]>> {
      const { data, error } = await client.from('handyman_invites').select('code, name, service, status, created_at').order('created_at', { ascending: false }).limit(30);
      if (error) return failed(error);
      const parsed = z.array(HandymanInviteRowSchema).safeParse(data);
      return parsed.success ? ok(parsed.data.map((r) => ({ code: r.code, name: r.name, service: r.service, status: r.status }))) : unexpected();
    },

    openDispute: (orderId: string, reason: string): Promise<ApiResult<null>> => call('open_dispute', { p_order: orderId, p_reason: reason }),

    /** Someone searched a category and found nobody. Sends the category only: no person, no place. */
    logUnmetDemand: (categoryId: string | null, term: string | null): Promise<ApiResult<null>> => call('log_unmet_demand', { p_category: categoryId, p_term: term, p_lat: null, p_lng: null }),
  };
};
export type RewardsApi = ReturnType<typeof createRewardsApi>;

/** The narrow set of actions the shared reward screens need. */
export const asRewardsActions = (api: RewardsApi): RewardsActions => ({
  progress: () => api.progress(), history: () => api.history(), unseen: () => api.unseen(), markSeen: (ids) => api.markSeen(ids),
});
