import { z } from 'zod';

export const RewardRuleSchema = z.object({
  id: z.string(),
  action: z.string(),
  audience: z.enum(['customer', 'vendor', 'driver', 'franchise']),
  coins: z.number().int().nonnegative(),
  minOrderValueMinor: z.number().int().nonnegative().optional(),
  minRating: z.number().min(1).max(5).optional(),
  oncePerUser: z.boolean().default(false),
  dailyCap: z.number().int().positive().optional(),
  active: z.boolean().default(true),
  startsAt: z.string().optional(),
  endsAt: z.string().optional(),
});
export type RewardRule = z.infer<typeof RewardRuleSchema>;

export type RewardEvent = { action: string; audience: RewardRule['audience']; orderValueMinor?: number; rating?: number; at: string };
export type RewardHistory = { grantedForRuleCount: number; grantedTodayForRule: number };

export const ruleMatches = (rule: RewardRule, ev: RewardEvent, hist: RewardHistory): boolean => {
  if (!rule.active || rule.action !== ev.action || rule.audience !== ev.audience) return false;
  if (rule.startsAt && ev.at < rule.startsAt) return false;
  if (rule.endsAt && ev.at > rule.endsAt) return false;
  if (rule.minOrderValueMinor !== undefined && (ev.orderValueMinor ?? 0) < rule.minOrderValueMinor) return false;
  if (rule.minRating !== undefined && (ev.rating ?? 0) < rule.minRating) return false;
  if (rule.oncePerUser && hist.grantedForRuleCount > 0) return false;
  if (rule.dailyCap !== undefined && hist.grantedTodayForRule >= rule.dailyCap) return false;
  return true;
};

/** Token value is stored at the rate in force at that moment so history keeps its value. */
export const tokenFiatValueMinor = (tokens: number, minorPerHundredTokens: number): number => Math.round((tokens * minorPerHundredTokens) / 100);
