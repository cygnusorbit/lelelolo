import { z } from 'zod';

/** What everyone may know about the beta: is it open, when it ends, and the reward promised to Founding vendors. */
export const BetaInfoSchema = z.object({ open: z.boolean(), ends_on: z.string().nullable(), reward: z.string() });
export type BetaInfo = { open: boolean; endsOn: string | null; reward: string };
export const toBetaInfo = (r: z.infer<typeof BetaInfoSchema>): BetaInfo => ({ open: r.open, endsOn: r.ends_on, reward: r.reward });
/** Shown until the answer arrives (and when the server cannot be reached): no Beta label, so nothing flashes. */
export const noBeta: BetaInfo = { open: false, endsOn: null, reward: '' };

/** The Master's numbers against the targets for ending the beta. A target of null means none is set. */
export const BetaProgressSchema = z.object({
  beta_open: z.boolean(), open_now: z.boolean(), ends_on: z.string().nullable(), founding_reward: z.string(),
  targets: z.object({ vendors: z.number().nullable(), jobs: z.number().nullable(), repeat: z.number().nullable() }),
  vendors: z.number(), jobs: z.number(), repeat_customers: z.number(), founding_vendors: z.number(),
});
export type BetaProgress = z.infer<typeof BetaProgressSchema>;

/** "12 of 20", or just "12" when no target is set. */
export const progressText = (value: number, target: number | null): string => (target === null ? String(value) : `${value} of ${target}`);
/** Has this number reached its target? False when there is no target. */
export const targetReached = (value: number, target: number | null): boolean => target !== null && value >= target;
