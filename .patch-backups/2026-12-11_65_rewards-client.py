"""Phase 12 (client): rewards, progress, invites, disputes, unmet demand.
Follows: platform.ts / trust.ts pattern (types + createXApi + ApiResult + fake-client tests).
Run: LELELOLO_ROOT=~/Desktop/lelelolo python3 .patch-backups/2026-12-11_65_rewards-client.py"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from _i18nlib import I18nPatch

p = I18nPatch("2026-12-11_65_rewards-client")

p.create("packages/types/src/rewardView.ts", r'''import { z } from 'zod';

export const ProgressRowSchema = z.object({ coins: z.number(), pending_coins: z.number(), xp: z.number().int(), level: z.number().int(), xp_for_next_level: z.number().int() });
export type Progress = { coins: number; pendingCoins: number; xp: number; level: number; xpForNextLevel: number };
export const toProgress = (r: z.infer<typeof ProgressRowSchema>): Progress => ({ coins: r.coins, pendingCoins: r.pending_coins, xp: r.xp, level: r.level, xpForNextLevel: r.xp_for_next_level });
export const emptyProgress: Progress = { coins: 0, pendingCoins: 0, xp: 0, level: 1, xpForNextLevel: 100 };
/** 0 to 1: how far through the current level. */
export const levelFraction = (p: Progress): number => {
  const start = (p.level - 1) * (p.level - 1) * 100;
  const span = p.xpForNextLevel - start;
  return span <= 0 ? 0 : Math.min(1, Math.max(0, (p.xp - start) / span));
};

export const RewardRowSchema = z.object({
  id: z.string().uuid(), amount: z.number().int(), xp: z.number().int(), reason: z.string(), status: z.enum(['granted', 'pending', 'reversed']),
  release_at: z.string().nullable(), created_at: z.string(), seen: z.boolean().optional(),
});
export type RewardView = { id: string; amount: number; xp: number; action: string; status: 'granted' | 'pending' | 'reversed'; releaseAtMs: number | null; createdAtMs: number; seen: boolean };
export const toRewardView = (r: z.infer<typeof RewardRowSchema>): RewardView => ({
  id: r.id, amount: r.amount, xp: r.xp, action: r.reason.startsWith('reward:') ? r.reason.slice(7) : r.reason, status: r.status,
  releaseAtMs: r.release_at === null ? null : Date.parse(r.release_at), createdAtMs: Date.parse(r.created_at), seen: r.seen ?? true,
});

const knownActions = ['order_done', 'review_written', 'review_with_photo', 'review_5_star', 'vendor_no_show', 'vendor_late_cancel', 'vendor_invited_first_job', 'invited_vendor_first_job', 'handyman_joined'] as const;
export type RewardReasonKey = `rewards.reason.${(typeof knownActions)[number]}` | 'rewards.reason.other';
/** Translation key that says why a reward was given. Unknown actions get a neutral line. */
export const rewardReasonKey = (action: string): RewardReasonKey => ((knownActions as readonly string[]).includes(action) ? (`rewards.reason.${action}` as RewardReasonKey) : 'rewards.reason.other');

export const UnseenRowSchema = z.object({ id: z.string().uuid(), amount: z.number().int(), xp: z.number().int(), reason: z.string() });

export type InviteKind = 'vendor' | 'handyman';
export const normaliseInviteCode = (raw: string): string => raw.trim().toUpperCase();
export const inviteKind = (raw: string): InviteKind | null => {
  const c = normaliseInviteCode(raw);
  if (/^V[0-9A-F]{7}$/.test(c)) return 'vendor';
  if (/^H[0-9A-F]{7}$/.test(c)) return 'handyman';
  return null;
};

export type HandymanDraft = { name: string; phone: string; service: string };
export const emptyHandymanDraft: HandymanDraft = { name: '', phone: '', service: '' };
export const handymanProblem = (d: HandymanDraft): 'rewards.err.name' | 'rewards.err.phone' | 'rewards.err.service' | null => {
  if (d.name.trim() === '' || d.name.trim().length > 60) return 'rewards.err.name';
  if (!/^[0-9+ -]{6,20}$/.test(d.phone.trim())) return 'rewards.err.phone';
  if (d.service.trim() === '' || d.service.trim().length > 60) return 'rewards.err.service';
  return null;
};
export const HandymanInviteRowSchema = z.object({ code: z.string(), name: z.string(), service: z.string(), status: z.enum(['sent', 'claimed', 'joined']), created_at: z.string() });
export type HandymanInviteView = { code: string; name: string; service: string; status: 'sent' | 'claimed' | 'joined' };

export type RewardsActions = {
  progress: () => Promise<{ ok: true; data: Progress } | { ok: false; message: string }>;
  history: () => Promise<{ ok: true; data: RewardView[] } | { ok: false; message: string }>;
  unseen: () => Promise<{ ok: true; data: RewardView[] } | { ok: false; message: string }>;
  markSeen: (ids: readonly string[]) => Promise<{ ok: boolean; message?: string }>;
};
''')
p.create("packages/types/src/rewardView.test.ts", r'''import { describe, expect, it } from 'vitest';
import { emptyHandymanDraft, handymanProblem, inviteKind, levelFraction, normaliseInviteCode, rewardReasonKey, toProgress, toRewardView } from './index';

describe('rewards helpers', () => {
  it('shows how far through a level someone is', () => {
    expect(levelFraction({ coins: 0, pendingCoins: 0, xp: 0, level: 1, xpForNextLevel: 100 })).toBe(0);
    expect(levelFraction({ coins: 0, pendingCoins: 0, xp: 50, level: 1, xpForNextLevel: 100 })).toBe(0.5);
    expect(levelFraction({ coins: 0, pendingCoins: 0, xp: 250, level: 2, xpForNextLevel: 400 })).toBe(0.5);
  });
  it('reads the progress row', () => {
    expect(toProgress({ coins: 5, pending_coins: 2, xp: 10, level: 1, xp_for_next_level: 100 })).toEqual({ coins: 5, pendingCoins: 2, xp: 10, level: 1, xpForNextLevel: 100 });
  });
  it('names the reason, with a neutral line for the unknown', () => {
    expect(rewardReasonKey('order_done')).toBe('rewards.reason.order_done');
    expect(rewardReasonKey('seed')).toBe('rewards.reason.other');
  });
  it('turns a ledger row into a view', () => {
    expect(toRewardView({ id: '123e4567-e89b-12d3-a456-426614174001', amount: 5, xp: 1, reason: 'reward:review_written', status: 'pending', release_at: '2026-12-20T00:00:00Z', created_at: '2026-12-11T00:00:00Z' }))
      .toMatchObject({ action: 'review_written', status: 'pending', seen: true, releaseAtMs: Date.parse('2026-12-20T00:00:00Z') });
  });
  it('tells vendor and handyman codes apart, ignoring case and spaces', () => {
    expect(inviteKind(' v1a2b3c4 ')).toBe('vendor');
    expect(inviteKind('H0000000')).toBe('handyman');
    expect(inviteKind('X1234567')).toBeNull();
    expect(inviteKind('V123')).toBeNull();
    expect(normaliseInviteCode(' ab ')).toBe('AB');
  });
  it('checks the handyman invite form', () => {
    expect(handymanProblem(emptyHandymanDraft)).toBe('rewards.err.name');
    expect(handymanProblem({ name: 'A', phone: 'abc', service: 'x' })).toBe('rewards.err.phone');
    expect(handymanProblem({ name: 'A', phone: '081 234 5678', service: ' ' })).toBe('rewards.err.service');
    expect(handymanProblem({ name: 'A', phone: '081 234 5678', service: 'Plumber' })).toBeNull();
  });
});
''')
p.replace_once("packages/types/src/index.ts", "export * from './shopfront';\n", "export * from './shopfront';\nexport * from './rewardView';\n")

p.create("packages/supabase/src/rewards.ts", r'''import type { SupabaseClient } from '@supabase/supabase-js';
import { z } from 'zod';
import {
  HandymanInviteRowSchema, ProgressRowSchema, RewardRowSchema, handymanProblem, inviteKind, normaliseInviteCode, toProgress, toRewardView,
  type HandymanDraft, type HandymanInviteView, type Progress, type RewardView, type RewardsActions,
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
    /** A new provider enters a code: a colleague's invite code, or the code from a customer's "Invite your handyman". */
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
''')
p.create("packages/supabase/src/rewards.test.ts", r'''import { describe, expect, it, vi } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createRewardsApi } from './rewards';

const ID = '123e4567-e89b-12d3-a456-426614174001';
const fake = (data: unknown, error: { message: string } | null = null) => {
  const spy = vi.fn();
  const done = { data, error };
  const chain: Record<string, unknown> = {};
  const handler: ProxyHandler<Record<string, unknown>> = { get: (_t, prop: string) => (prop === 'then' ? (r: (v: unknown) => void) => r(done) : (...a: unknown[]) => { spy(prop, ...a); return new Proxy(chain, handler); }) };
  const client = { from: (t: string) => { spy('from', t); return new Proxy(chain, handler); }, rpc: (n: string, a?: unknown) => { spy('rpc', n, a); return Promise.resolve(done); } } as unknown as SupabaseClient;
  return { client, spy };
};

describe('rewards api', () => {
  it('reads progress and history', async () => {
    expect(await createRewardsApi(fake({ coins: 5, pending_coins: 1, xp: 2, level: 1, xp_for_next_level: 100 }).client).progress()).toEqual({ ok: true, data: { coins: 5, pendingCoins: 1, xp: 2, level: 1, xpForNextLevel: 100 } });
    const h = await createRewardsApi(fake([{ id: ID, amount: 5, xp: 0, reason: 'reward:order_done', status: 'granted', release_at: null, created_at: '2026-12-11T00:00:00Z', seen: false }]).client).history();
    expect(h.ok && h.data[0]).toMatchObject({ action: 'order_done', seen: false });
    expect((await createRewardsApi(fake([{ id: 'bad' }]).client).history()).ok).toBe(false);
  });
  it('reads the unseen rewards for the pop-up and marks them seen only when there are some', async () => {
    const { client, spy } = fake([{ id: ID, amount: 5, xp: 1, reason: 'reward:order_done' }]);
    const api = createRewardsApi(client);
    const u = await api.unseen();
    expect(u.ok && u.data[0]).toMatchObject({ amount: 5, seen: false, status: 'granted' });
    await api.markSeen([]);
    expect(spy).not.toHaveBeenCalledWith('rpc', 'mark_rewards_seen', expect.anything());
    await api.markSeen([ID]);
    expect(spy).toHaveBeenCalledWith('rpc', 'mark_rewards_seen', { p_ids: [ID] });
  });
  it('sends a vendor code and a handyman code to the right function', async () => {
    const a = fake(null);
    expect(await createRewardsApi(a.client).redeemInvite(' v1234abcd ')).toMatchObject({ ok: false });
    expect(await createRewardsApi(a.client).redeemInvite(' v1a2b3c4 ')).toEqual({ ok: true, data: { kind: 'vendor', draft: null } });
    expect(a.spy).toHaveBeenCalledWith('rpc', 'use_invite_code', { p_code: 'V1A2B3C4' });
    const b = fake({ name: 'Somchai', service: 'Plumber' });
    expect(await createRewardsApi(b.client).redeemInvite('H1A2B3C4')).toEqual({ ok: true, data: { kind: 'handyman', draft: { name: 'Somchai', service: 'Plumber' } } });
    expect(b.spy).toHaveBeenCalledWith('rpc', 'claim_handyman_invite', { p_code: 'H1A2B3C4' });
    expect((await createRewardsApi(fake(null).client).redeemInvite('nonsense')).ok).toBe(false);
  });
  it('checks the handyman form before calling the server', async () => {
    const { client, spy } = fake('H1A2B3C4');
    const api = createRewardsApi(client);
    expect((await api.inviteHandyman({ name: '', phone: '081', service: 'x' })).ok).toBe(false);
    expect(spy).not.toHaveBeenCalled();
    expect(await api.inviteHandyman({ name: ' Somchai ', phone: '081 234 5678', service: 'Plumber' })).toEqual({ ok: true, data: 'H1A2B3C4' });
    expect(spy).toHaveBeenCalledWith('rpc', 'invite_handyman', { p_name: 'Somchai', p_phone: '081 234 5678', p_service: 'Plumber' });
  });
  it('never sends a place with unmet demand, and passes disputes through', async () => {
    const { client, spy } = fake(null);
    const api = createRewardsApi(client);
    await api.logUnmetDemand(ID, null);
    expect(spy).toHaveBeenCalledWith('rpc', 'log_unmet_demand', { p_category: ID, p_term: null, p_lat: null, p_lng: null });
    await api.openDispute(ID, 'Not paid');
    expect(spy).toHaveBeenCalledWith('rpc', 'open_dispute', { p_order: ID, p_reason: 'Not paid' });
  });
  it('shows friendly text for database errors', async () => {
    const r = await createRewardsApi(fake(null, { message: 'this order already has an open dispute' }).client).openDispute(ID, 'x');
    expect(r.ok).toBe(false);
  });
});
''')
p.replace_once("packages/supabase/src/index.ts", "export * from './shopfront';\n", "export * from './shopfront';\nexport * from './rewards';\n")
H = "packages/supabase/src/hooks.ts"
p.replace_once(H, "import { createShopFrontApi, type ShopFrontApi } from './shopfront';", "import { createShopFrontApi, type ShopFrontApi } from './shopfront';\nimport { createRewardsApi, type RewardsApi } from './rewards';")
p.replace_once(H, "shopFront: ShopFrontApi };", "shopFront: ShopFrontApi; rewards: RewardsApi };")
p.replace_once(H, "shopFront: createShopFrontApi(client) } : null)", "shopFront: createShopFrontApi(client), rewards: createRewardsApi(client) } : null)")

p.replace_once("packages/types/src/orderView.ts", "    [/^not allowed$/i, 'err.noAccess'],", """    [/already has an open dispute/i, 'err.disputeOpen'],
    [/only finished orders can be disputed/i, 'err.disputeNotDone'],
    [/too old to dispute/i, 'err.disputeOld'],
    [/say what went wrong|the reason is too long/i, 'err.disputeReason'],
    [/code not found/i, 'err.codeNotFound'],
    [/you cannot use your own code|you cannot claim your own invite/i, 'err.ownCode'],
    [/already used a code|already claimed an invite|invite was already used/i, 'err.codeUsed'],
    [/codes can only be used before/i, 'err.codeTooLate'],
    [/too many invites/i, 'err.tooManyInvites'],
    [/^not allowed$/i, 'err.noAccess'],""")

rows = [
 ('err.disputeOpen','This order already has an open problem report','คำสั่งซื้อนี้มีการแจ้งปัญหาที่ยังเปิดอยู่'),
 ('err.disputeNotDone','You can report a problem only after the order is finished','แจ้งปัญหาได้หลังจากงานเสร็จเท่านั้น'),
 ('err.disputeOld','This order is too old to report','คำสั่งซื้อนี้เก่าเกินกว่าจะแจ้งปัญหา'),
 ('err.disputeReason','Tell us briefly what went wrong (up to 500 characters)','เล่าสั้นๆ ว่าเกิดอะไรขึ้น (ไม่เกิน 500 ตัวอักษร)'),
 ('err.codeNotFound','We could not find that code','ไม่พบรหัสนี้'),
 ('err.ownCode','You cannot use your own code','ใช้รหัสของตัวเองไม่ได้'),
 ('err.codeUsed','A code was already used on this account, or this invite was already taken','บัญชีนี้ใช้รหัสไปแล้ว หรือคำเชิญนี้ถูกใช้แล้ว'),
 ('err.codeTooLate','Codes can only be used before your shop is approved','ใช้รหัสได้ก่อนที่ร้านจะได้รับการอนุมัติเท่านั้น'),
 ('err.tooManyInvites','You have sent too many invites for now','คุณส่งคำเชิญมากเกินไปแล้ว'),
 ('rewards.err.name','Enter their name','ใส่ชื่อ'),('rewards.err.phone','Enter a valid phone number','ใส่เบอร์โทรที่ถูกต้อง'),('rewards.err.service','Enter what they do','ใส่ประเภทบริการ'),
 ('rewards.err.code','That code does not look right','รหัสนี้ไม่ถูกต้อง'),
 ('rewards.title','Rewards','รางวัล'),('rewards.coins','{{n}} coins','{{n}} เหรียญ'),('rewards.pending','{{n}} coins on hold','{{n}} เหรียญที่รอปล่อย'),
 ('rewards.level','Level {{n}}','เลเวล {{n}}'),('rewards.xp','{{xp}} of {{next}} XP','{{xp}} จาก {{next}} XP'),
 ('rewards.history','History','ประวัติ'),('rewards.none','Nothing yet. Rewards appear here as you use the app.','ยังไม่มี รางวัลจะแสดงที่นี่เมื่อคุณใช้งานแอป'),
 ('rewards.status.pending','On hold until {{date}}','รอปล่อยหลังวันที่ {{date}}'),('rewards.status.reversed','Taken back','ถูกยกเลิก'),('rewards.status.granted','Received','ได้รับแล้ว'),
 ('rewards.popup.title','You earned a reward!','คุณได้รับรางวัล!'),('rewards.popup.amount','+{{n}} coins','+{{n}} เหรียญ'),('rewards.popup.xp','+{{n}} XP','+{{n}} XP'),('rewards.popup.close','Nice','เยี่ยม'),
 ('rewards.reason.order_done','A finished order','งานที่เสร็จสมบูรณ์'),('rewards.reason.review_written','Writing a review','การเขียนรีวิว'),('rewards.reason.review_with_photo','A review with a photo','รีวิวพร้อมรูปภาพ'),
 ('rewards.reason.review_5_star','A 5-star review','รีวิว 5 ดาว'),('rewards.reason.vendor_no_show','Sorry the provider did not show up','ขออภัยที่ผู้ให้บริการไม่มา'),('rewards.reason.vendor_late_cancel','Sorry for the late cancellation','ขออภัยที่ยกเลิกกระชั้นชิด'),
 ('rewards.reason.vendor_invited_first_job','Your invited colleague finished a first job','เพื่อนที่คุณชวนทำงานแรกสำเร็จ'),('rewards.reason.invited_vendor_first_job','Your first job after being invited','งานแรกหลังได้รับคำเชิญ'),
 ('rewards.reason.handyman_joined','The handyman you invited joined','ช่างที่คุณเชิญเข้าร่วมแล้ว'),('rewards.reason.other','Other','อื่นๆ'),
 ('invite.vendor.title','Invite a colleague','ชวนเพื่อนร่วมอาชีพ'),('invite.vendor.help','Share your code. When they are approved and finish a first job, you both earn coins.','แชร์รหัสของคุณ เมื่อเพื่อนได้รับอนุมัติและทำงานแรกสำเร็จ ทั้งคู่จะได้รับเหรียญ'),
 ('invite.vendor.share','Join me on lelelolo, the nearby services app. Use my invite code {{code}} when you sign up.','มาร่วมงานกับฉันบน lelelolo แอปบริการใกล้ตัว ใช้รหัสเชิญ {{code}} ตอนสมัคร'),
 ('invite.share','Share','แชร์'),('invite.yourCode','Your code','รหัสของคุณ'),
 ('invite.redeem.title','Have an invite code?','มีรหัสเชิญไหม'),('invite.redeem.label','Invite code','รหัสเชิญ'),('invite.redeem.go','Use code','ใช้รหัส'),
 ('invite.redeem.ok','Code accepted.','ยอมรับรหัสแล้ว'),('invite.redeem.draft','Invited as {{name}}, {{service}}. Finish your profile to get approved.','ได้รับเชิญในชื่อ {{name}} ประเภท {{service}} กรอกโปรไฟล์ให้ครบเพื่อรับการอนุมัติ'),
 ('invite.handyman.title','Invite your handyman','ชวนช่างประจำของคุณ'),('invite.handyman.help','Know someone great who is not on lelelolo yet? Send an invite. You earn coins when they join.','รู้จักคนเก่งที่ยังไม่อยู่ใน lelelolo? ส่งคำเชิญ คุณจะได้รับเหรียญเมื่อเขาเข้าร่วม'),
 ('invite.handyman.name','Their name','ชื่อของเขา'),('invite.handyman.phone','Their phone number','เบอร์โทรของเขา'),('invite.handyman.service','What they do','เขาทำอะไร'),
 ('invite.handyman.send','Create invite','สร้างคำเชิญ'),('invite.handyman.share','Hi {{name}}, I use lelelolo to find trusted local services. Join with my invite code {{code}} and get your shop listed.','สวัสดี {{name}} ฉันใช้ lelelolo หาบริการท้องถิ่นที่ไว้ใจได้ มาร่วมด้วยรหัสเชิญ {{code}} แล้วเปิดร้านของคุณ'),
 ('invite.handyman.sent','Invite ready. Share it with {{name}}.','สร้างคำเชิญแล้ว แชร์ให้ {{name}}'),('invite.handyman.list','Your invites','คำเชิญของคุณ'),
 ('invite.status.sent','Waiting','รอตอบรับ'),('invite.status.claimed','Opened','เปิดแล้ว'),('invite.status.joined','Joined','เข้าร่วมแล้ว'),
 ('trust.dispute.title','Report a problem','แจ้งปัญหา'),('trust.dispute.help','Tell us what went wrong. Our team will look at it and may hold the rewards for this order.','เล่าว่าเกิดอะไรขึ้น ทีมงานจะตรวจสอบและอาจพักรางวัลของงานนี้'),
 ('trust.dispute.reason','What went wrong?','เกิดอะไรขึ้น'),('trust.dispute.send','Send report','ส่งรายงาน'),('trust.dispute.sent','Thank you. We will look into it.','ขอบคุณ เราจะตรวจสอบ'),
]
for k, en, th in rows: p.add(k, en, th)
p.finish()
print("\n".join(p.notes))
