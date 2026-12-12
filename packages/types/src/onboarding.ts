import { z } from 'zod';

/** Where the first-run choices are kept on the phone. */
export const ONBOARDING_KEY = 'lelelolo.onboarding.v1';

/**
 * What the person chose the first time they opened the app. `synced` is false until the terms and analytics choices have reached the server
 * (they can only be saved there once the person is signed in).
 */
export const OnboardingStateSchema = z.object({ done: z.boolean(), analytics: z.boolean(), termsAt: z.string().nullable(), synced: z.boolean() });
export type OnboardingState = z.infer<typeof OnboardingStateSchema>;

export const finishedOnboarding = (analytics: boolean, now: Date): OnboardingState => ({ done: true, analytics, termsAt: now.toISOString(), synced: false });

/** The saved choices, or null when nothing valid is saved (the first-run flow then shows). */
export const parseOnboarding = (raw: string | null): OnboardingState | null => {
  if (!raw) return null;
  try {
    const parsed = OnboardingStateSchema.safeParse(JSON.parse(raw));
    return parsed.success ? parsed.data : null;
  } catch { return null; }
};

/** The full web address of a page on the website, or null when the website address is not set for this build. */
export const legalUrl = (base: string | undefined | null, page: 'terms' | 'privacy'): string | null => {
  const trimmed = base?.trim().replace(/\/+$/, '');
  return trimmed && /^https?:\/\//.test(trimmed) ? `${trimmed}/${page}` : null;
};
