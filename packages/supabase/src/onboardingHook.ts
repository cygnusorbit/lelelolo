import { useCallback, useEffect, useRef, useState } from 'react';
import { finishedOnboarding, ONBOARDING_KEY, parseOnboarding, type OnboardingState } from '@lelelolo/types';
import type { Analytics } from './analytics';
import type { PlatformApi } from './platform';

export type OnboardingStorage = { getItem: (key: string) => Promise<string | null>; setItem: (key: string, value: string) => Promise<unknown> };
export type OnboardingGateDeps = {
  storage: OnboardingStorage;
  analytics: Analytics;
  app: 'customer' | 'vendor';
  /** Null until the database connection is ready. */
  platform: PlatformApi | null;
  signedIn: boolean;
};

/**
 * Runs the first-run flow once per phone. Returns whether to show it and what to do when it is finished.
 * After the person signs in, the accepted terms and the analytics choice are saved on the server once. Analytics follows the saved choice:
 * the phone's copy until it reaches the server, then whatever the server says (so a change in Settings counts straight away on the next start).
 * Starts as "not ready" so the flow never flashes for someone who already finished it.
 */
export const useOnboardingGate = ({ storage, analytics, app, platform, signedIn }: OnboardingGateDeps) => {
  const [ready, setReady] = useState(false);
  const [state, setState] = useState<OnboardingState | null>(null);
  const signInTracked = useRef(false);

  const save = useCallback(async (next: OnboardingState) => {
    setState(next);
    try { await storage.setItem(ONBOARDING_KEY, JSON.stringify(next)); } catch { /* not remembered: the flow shows again next time, which is harmless */ }
  }, [storage]);

  useEffect(() => {
    let alive = true;
    void storage.getItem(ONBOARDING_KEY).then((raw) => { if (alive) { setState(parseOnboarding(raw)); setReady(true); } }, () => { if (alive) setReady(true); });
    return () => { alive = false; };
  }, [storage]);

  useEffect(() => {
    if (!state?.done || state.synced) analytics.setConsent(!!state?.done && state.analytics);
  }, [state, analytics]);

  useEffect(() => {
    if (!state?.done || !signedIn || !platform) return;
    let alive = true;
    if (!state.synced) {
      void platform.acceptTerms(state.analytics).then((r) => { if (alive && r.ok) void save({ ...state, synced: true }); });
    } else {
      void platform.getConsents().then((r) => { if (alive && r.ok) analytics.setConsent(r.data.analytics); });
    }
    return () => { alive = false; };
  }, [state, signedIn, platform, analytics, save]);

  useEffect(() => {
    if (!signedIn || signInTracked.current) return;
    signInTracked.current = true;
    analytics.track('sign_in', { app });
  }, [signedIn, analytics, app]);

  const finish = useCallback((analyticsChoice: boolean) => {
    analytics.setConsent(analyticsChoice);
    analytics.track('onboarding_done', { app });
    void save(finishedOnboarding(analyticsChoice, new Date()));
  }, [analytics, app, save]);

  return { show: ready && !state?.done, finish };
};
