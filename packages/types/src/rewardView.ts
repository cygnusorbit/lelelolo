import { z } from 'zod';

const BadgeRowSchema = z.object({ code: z.string(), name_en: z.string(), icon: z.string(), awarded_at: z.string() });
/** my_progress(). The value and badges arrive from migration 0020 on; an older database simply leaves them out. */
export const MemberTierSchema = z.object({ id: z.string().uuid().optional(), from_level: z.number().int(), name_en: z.string(), benefits_en: z.string() });
/** my_member() (migration 0064): the tier, the next tier and the Star rank (null until there are enough ratings or when the Master switched it off). */
export const MemberRowSchema = z.object({
  level: z.number().int(), tier: MemberTierSchema, next_tier: MemberTierSchema.nullable(),
  star_rank_on: z.boolean(), star_rank_min: z.number().int(), star_count: z.number().int(), star_rank: z.coerce.number().nullable(),
});
/** my_ranking() (migration 0076): a Vendor's own score, place, status and the points each part gives. A shop that is not approved and published is not ranked yet. */
const MyRankingPointsSchema = z.object({ stars: z.coerce.number(), replies: z.coerce.number(), finished_jobs: z.coerce.number(), cancellations: z.coerce.number(), new_vendor: z.coerce.number() });
export const MyRankingRowSchema = z.union([
  z.object({ ranked: z.literal(false) }),
  z.object({
    ranked: z.literal(true), score: z.coerce.number(), place: z.number().int(), of: z.number().int(), top_rated: z.boolean(), pinned: z.boolean(), sponsored: z.boolean(),
    stars: z.coerce.number(), review_count: z.number().int(), reply_rate: z.coerce.number(), done: z.number().int(), cancelled: z.number().int(), completed_cap: z.number().int(), points: MyRankingPointsSchema,
  }),
]);
export type MyRanking = z.infer<typeof MyRankingRowSchema>;
/** Points are shown to one decimal. */
export const roundPoints = (n: number): number => Math.round(n * 10) / 10;

/** leaderboard() (migration 0063): the best-rated vendors by weighted stars. */
export const LeaderRowSchema = z.object({ place: z.number().int(), vendor_id: z.string().uuid(), shop_name: z.string(), stars: z.coerce.number(), review_count: z.number().int() });
export type LeaderRow = z.infer<typeof LeaderRowSchema>;
/** A Leaderboard row with the shop's thumbnail path (vendors.profile_photo_path), null when the vendor has no photo. */
export type LeaderEntry = LeaderRow & { photoPath: string | null };
/** `other` is the name and benefits in a language other than English, when the Master wrote them (Thai included; filled by the rewards api). */
export type MemberTier = z.infer<typeof MemberTierSchema> & { other?: { name?: string; benefits?: string } };
export type Member = z.infer<typeof MemberRowSchema>;
/** The name or benefits text in the person's language. */
export const tierText = (tier: MemberTier, locale: string): { name: string; benefits: string } => {
  // English is the base text; every other language (Thai included) comes from `other`, and an empty one shows English.
  const base = { name: tier.name_en, benefits: tier.benefits_en };
  const name = tier.other?.name?.trim();
  const benefits = tier.other?.benefits?.trim();
  return { name: name ? name : base.name, benefits: benefits ? benefits : base.benefits };
};

export const ProgressRowSchema = z.object({
  coins: z.number(), pending_coins: z.number(), xp: z.number().int(), level: z.number().int(), xp_for_next_level: z.number().int(),
  coins_value_minor: z.number().int().nullable().optional(), currency: z.string().optional(), badges: z.array(BadgeRowSchema).optional(),
});
export type BadgeView = { code: string; nameEn: string; icon: string; awardedAtMs: number; other?: string };
/** coinsValueMinor: what the coins are worth in minor units of the Country's currency at today's rate; null until the Master sets a coin value. */
export type Progress = { coins: number; pendingCoins: number; xp: number; level: number; xpForNextLevel: number; coinsValueMinor: number | null; badges: BadgeView[] };
export const toProgress = (r: z.infer<typeof ProgressRowSchema>): Progress => ({
  coins: r.coins, pendingCoins: r.pending_coins, xp: r.xp, level: r.level, xpForNextLevel: r.xp_for_next_level, coinsValueMinor: r.coins_value_minor ?? null,
  badges: (r.badges ?? []).map((b) => ({ code: b.code, nameEn: b.name_en, icon: b.icon, awardedAtMs: Date.parse(b.awarded_at) })),
});
export const emptyProgress: Progress = { coins: 0, pendingCoins: 0, xp: 0, level: 1, xpForNextLevel: 100, coinsValueMinor: null, badges: [] };
/** A badge's name in the app's language: the name the Master wrote for that language (other, Thai included), else English. */
export const badgeName = (b: BadgeView): string => (b.other && b.other.trim() !== '' ? b.other : b.nameEn);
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
