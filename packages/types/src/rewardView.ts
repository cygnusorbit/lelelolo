import { z } from 'zod';

const BadgeRowSchema = z.object({ code: z.string(), name_en: z.string(), name_th: z.string(), icon: z.string(), awarded_at: z.string() });
/** my_progress(). The value and badges arrive from migration 0020 on; an older database simply leaves them out. */
export const ProgressRowSchema = z.object({
  coins: z.number(), pending_coins: z.number(), xp: z.number().int(), level: z.number().int(), xp_for_next_level: z.number().int(),
  coins_value_minor: z.number().int().nullable().optional(), currency: z.string().optional(), badges: z.array(BadgeRowSchema).optional(),
});
export type BadgeView = { code: string; nameEn: string; nameTh: string; icon: string; awardedAtMs: number };
/** coinsValueMinor: what the coins are worth in satang at today's rate; null until the Master sets a coin value. */
export type Progress = { coins: number; pendingCoins: number; xp: number; level: number; xpForNextLevel: number; coinsValueMinor: number | null; badges: BadgeView[] };
export const toProgress = (r: z.infer<typeof ProgressRowSchema>): Progress => ({
  coins: r.coins, pendingCoins: r.pending_coins, xp: r.xp, level: r.level, xpForNextLevel: r.xp_for_next_level, coinsValueMinor: r.coins_value_minor ?? null,
  badges: (r.badges ?? []).map((b) => ({ code: b.code, nameEn: b.name_en, nameTh: b.name_th, icon: b.icon, awardedAtMs: Date.parse(b.awarded_at) })),
});
export const emptyProgress: Progress = { coins: 0, pendingCoins: 0, xp: 0, level: 1, xpForNextLevel: 100, coinsValueMinor: null, badges: [] };
/** A badge's name in the app's language (the Master writes both). */
export const badgeName = (b: BadgeView, locale: 'en' | 'th'): string => (locale === 'th' ? b.nameTh : b.nameEn);
/** 0 to 1: how far through the current level. */
export const levelFraction = (p: Pick<Progress, 'xp' | 'level' | 'xpForNextLevel'>): number => {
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
